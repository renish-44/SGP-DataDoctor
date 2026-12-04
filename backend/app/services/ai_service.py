"""Metadata-only AI Service with Async Local Ollama (httpx) and Cloud/Rule-Based Fallback."""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional
import httpx

from datadoctor.ai.factory import DEFAULT_MODELS, get_provider
from ..config import get_settings

logger = logging.getLogger(__name__)

MAX_HISTORY_MESSAGES = 12
MAX_MESSAGE_CHARS = 4000


class OllamaConnectionError(Exception):
    """Raised when the local Ollama server cannot be reached."""


class OllamaModelNotFoundError(Exception):
    """Raised when the requested Ollama model is not downloaded locally."""


class OllamaTimeoutError(Exception):
    """Raised when Ollama exceeds the configured response timeout."""


class OllamaServiceError(Exception):
    """Raised when Ollama returns an unexpected HTTP or resource error."""


def _resolve_ollama_config(
    model_name: Optional[str] = None,
    base_url: Optional[str] = None,
) -> tuple[str, str, float]:
    settings = get_settings()
    url = (base_url or settings.OLLAMA_BASE_URL or settings.OLLAMA_HOST or "http://localhost:11434").rstrip("/")
    model = (model_name or settings.OLLAMA_MODEL or settings.DEFAULT_AI_MODEL or "llama3.2").strip()
    timeout = float(settings.OLLAMA_TIMEOUT_SECONDS or 60.0)
    return url, model, timeout


def _build_privacy_safe_snapshot(
    dataset_name: str,
    eda: Dict[str, Any],
    quality: Dict[str, Any],
) -> str:
    """Build a purely statistical/metadata snapshot — ZERO raw dataset rows."""
    ov = eda.get("overview", {})
    lines = [
        f"Dataset Name: {dataset_name}",
        f"Rows: {ov.get('total_rows', 0):,} | Columns: {ov.get('total_columns', 0)}",
        f"Memory Usage: {ov.get('memory_usage_mb', 0)} MB",
        f"Data Quality Score: {quality.get('quality_score', 'N/A')}/100 ({quality.get('health_status', 'Unknown')})",
        f"Missing Values: {ov.get('total_missing_values', 0):,} ({ov.get('missing_percentage', 0)}%)",
        f"Duplicate Rows: {ov.get('duplicate_rows', 0):,} ({ov.get('duplicate_percentage', 0)}%)",
        f"Constant Columns: {', '.join(ov.get('constant_columns', [])) or 'None'}",
        f"Numeric Columns ({ov.get('numeric_columns_count', 0)}): {', '.join(ov.get('numeric_columns', [])) or 'None'}",
        f"Categorical Columns ({ov.get('categorical_columns_count', 0)}): {', '.join(ov.get('categorical_columns', [])) or 'None'}",
        "",
        "Column Names, Data Types & Statistical Summary:",
    ]

    for col in eda.get("column_stats", [])[:40]:
        if col.get("kind") == "numeric":
            lines.append(
                f"  - {col['column']} ({col['dtype']}): mean={col.get('mean')}, median={col.get('median')}, "
                f"std={col.get('std')}, min={col.get('min')}, q1={col.get('q1')}, q3={col.get('q3')}, max={col.get('max')}, "
                f"skew={col.get('skewness')}, missing={col.get('missing_count', 0)} ({col.get('missing_percentage')}%), "
                f"iqr_outliers={col.get('outliers_iqr_count', 0)}"
            )
        else:
            lines.append(
                f"  - {col['column']} ({col['dtype']}): unique={col.get('unique_count')}, "
                f"mode={col.get('mode')}, missing={col.get('missing_count', 0)} ({col.get('missing_percentage')}%)"
            )

    outliers = eda.get("outliers", [])
    if outliers:
        lines.append("\nOutlier Summary:")
        for out in outliers[:15]:
            lines.append(
                f"  - {out['column']}: {out.get('iqr_outliers', 0)} IQR outliers ({out.get('iqr_percentage', 0)}%), "
                f"fences=[{out.get('lower_fence')}, {out.get('upper_fence')}]"
            )

    strong_pairs = eda.get("correlations", {}).get("strong_pairs", [])
    if strong_pairs:
        lines.append("\nStrong Correlations (|r| >= 0.6):")
        for pair in strong_pairs[:15]:
            lines.append(f"  - {pair['pair']}: r={pair['correlation']} ({pair['direction']})")

    issues = quality.get("issues", [])
    if issues:
        lines.append("\nDetected Data Quality Issues:")
        for issue in issues[:15]:
            lines.append(
                f"  - [{issue['severity']}] {issue['issue_name']} on {issue['affected_column']}: "
                f"{issue['affected_records']} records ({issue['affected_percentage']}%) — {issue['suggested_solution']}"
            )

    return "\n".join(lines)


def _match_model_name(target: str, available_models: List[str]) -> Optional[str]:
    target_lower = target.lower().strip()
    for name in available_models:
        if name.lower() == target_lower:
            return name
    if ":" not in target_lower:
        for name in available_models:
            if name.lower() == f"{target_lower}:latest":
                return name
        for name in available_models:
            if name.lower().split(":")[0] == target_lower:
                return name
    return None


async def check_ollama_connection(base_url: Optional[str] = None) -> Dict[str, Any]:
    """Check whether the local Ollama server is reachable and list installed models."""
    url, _, _ = _resolve_ollama_config(base_url=base_url)
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{url}/api/tags")
            resp.raise_for_status()
            payload = resp.json()
            models = [m.get("name") for m in payload.get("models", []) if m.get("name")]
            return {
                "connected": True,
                "base_url": url,
                "models": models,
                "model_details": [
                    {
                        "name": m.get("name"),
                        "size": m.get("size"),
                        "parameter_size": (m.get("details") or {}).get("parameter_size"),
                        "family": (m.get("details") or {}).get("family"),
                    }
                    for m in payload.get("models", [])
                    if m.get("name")
                ],
                "error": None,
            }
    except (httpx.ConnectError, httpx.TimeoutException, httpx.HTTPError) as exc:
        logger.warning("Ollama connection check failed for %s: %s", url, exc)
        return {
            "connected": False,
            "base_url": url,
            "models": [],
            "model_details": [],
            "error": "Ollama is not connected. Please start Ollama on your computer.",
        }


async def check_model_availability(
    model_name: Optional[str] = None,
    base_url: Optional[str] = None,
) -> Dict[str, Any]:
    """Check Ollama server connectivity and whether the configured model is downloaded."""
    settings = get_settings()
    url, target_model, _ = _resolve_ollama_config(model_name=model_name, base_url=base_url)
    conn = await check_ollama_connection(base_url=url)

    if not conn["connected"]:
        return {
            "status": "DISCONNECTED",
            "connected": False,
            "model_available": False,
            "provider": settings.AI_PROVIDER,
            "model": target_model,
            "resolved_model": None,
            "base_url": url,
            "available_models": [],
            "message": "Ollama is not connected. Please start Ollama on your computer.",
        }

    matched = _match_model_name(target_model, conn["models"])
    if not matched:
        return {
            "status": "MODEL NOT FOUND",
            "connected": True,
            "model_available": False,
            "provider": settings.AI_PROVIDER,
            "model": target_model,
            "resolved_model": None,
            "base_url": url,
            "available_models": conn["models"],
            "message": f"AI model not found. Please download {target_model} using ollama pull {target_model}.",
        }

    return {
        "status": "CONNECTED",
        "connected": True,
        "model_available": True,
        "provider": settings.AI_PROVIDER,
        "model": target_model,
        "resolved_model": matched,
        "base_url": url,
        "available_models": conn["models"],
        "message": f"Connected to local Ollama ({matched}).",
    }


def _sanitize_history(messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
    cleaned: List[Dict[str, str]] = []
    for item in messages[-MAX_HISTORY_MESSAGES:]:
        role = str(item.get("role", "")).strip().lower()
        content = str(item.get("content", "")).strip()
        if role in ("user", "assistant") and content:
            cleaned.append({"role": role, "content": content[:MAX_MESSAGE_CHARS]})
    return cleaned


async def generate_ai_response(
    messages: List[Dict[str, str]],
    model_name: Optional[str] = None,
    system_prompt: Optional[str] = None,
    base_url: Optional[str] = None,
) -> Dict[str, Any]:
    """Send chat messages asynchronously to local Ollama POST /api/chat via httpx."""
    url, target_model, timeout = _resolve_ollama_config(model_name=model_name, base_url=base_url)

    payload_messages: List[Dict[str, str]] = []
    if system_prompt:
        payload_messages.append({"role": "system", "content": system_prompt})
    payload_messages.extend(_sanitize_history(messages))

    if not any(m["role"] == "user" for m in payload_messages):
        raise ValueError("At least one non-empty user message is required.")

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(
                f"{url}/api/chat",
                json={
                    "model": target_model,
                    "messages": payload_messages,
                    "stream": False,
                },
            )
    except httpx.ConnectError as exc:
        raise OllamaConnectionError(
            "Ollama is not connected. Please start Ollama on your computer."
        ) from exc
    except httpx.TimeoutException as exc:
        raise OllamaTimeoutError(
            "Local Ollama took too long to respond. Try a shorter question or verify local system resources."
        ) from exc
    except httpx.HTTPError as exc:
        logger.error("HTTPX error communicating with Ollama: %s", exc)
        raise OllamaServiceError("Unable to communicate with the local Ollama server.") from exc

    if resp.status_code == 404:
        raise OllamaModelNotFoundError(
            f"AI model not found. Please download {target_model} using ollama pull {target_model}."
        )
    if resp.status_code == 429:
        raise OllamaServiceError("Ollama is currently busy (rate/resource limit). Please retry shortly.")
    if resp.status_code >= 400:
        err_text = ""
        try:
            err_text = str(resp.json().get("error", ""))
        except Exception:
            err_text = resp.text[:200]
        if "not found" in err_text.lower():
            raise OllamaModelNotFoundError(
                f"AI model not found. Please download {target_model} using ollama pull {target_model}."
            )
        logger.error("Ollama returned HTTP %s: %s", resp.status_code, err_text)
        raise OllamaServiceError("Ollama encountered an error while generating a response.")

    data = resp.json()
    reply_text = ((data.get("message") or {}).get("content") or "").strip()
    if not reply_text:
        raise OllamaServiceError("Ollama returned an empty response.")

    return {
        "answer": reply_text,
        "mode": "ai",
        "provider": "ollama",
        "model": data.get("model", target_model),
        "privacy_note": "Local Ollama metadata-only inference; zero data left your machine.",
    }


async def chat_with_dataset(
    dataset_name: str,
    question: str,
    eda: Dict[str, Any],
    quality: Dict[str, Any],
    history: Optional[List[Dict[str, str]]] = None,
    model_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate a dataset-aware response using only statistical metadata & EDA summaries."""
    snapshot = _build_privacy_safe_snapshot(dataset_name, eda, quality)
    system_prompt = (
        "You are DataDoctor AI ('Your Intelligent Data Health Assistant'), an expert data scientist, "
        "EDA specialist, and data quality engineer. You help users analyze datasets, diagnose missing values, "
        "duplicates, outliers, data types, correlations, feature engineering, preprocessing, visualization, "
        "and machine learning readiness.\n\n"
        "You are given ONLY statistical summaries and metadata for the user's selected dataset (never raw rows). "
        "Ground your answers strictly in the dataset profile below, use clear Markdown headings or bullet points, "
        "and give concrete, actionable steps.\n\n"
        f"=== Selected Dataset Statistical Profile ===\n{snapshot}"
    )

    convo = list(history or [])
    convo.append({"role": "user", "content": question})

    return await generate_ai_response(
        messages=convo,
        model_name=model_name,
        system_prompt=system_prompt,
    )


async def get_dataset_recommendations(
    dataset_name: str,
    eda: Dict[str, Any],
    quality: Dict[str, Any],
    model_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate structured data cleaning, preprocessing, and ML readiness recommendations."""
    prompt = (
        "Analyze this dataset profile and provide structured recommendations covering:\n"
        "1. Key Data Quality Issues & Root Causes\n"
        "2. Recommended Data Cleaning & Imputation Operations\n"
        "3. Feature Engineering & Preprocessing Steps\n"
        "4. Machine Learning Readiness Assessment\n"
        "5. Most Useful Visualizations to Explore"
    )
    return await chat_with_dataset(
        dataset_name=dataset_name,
        question=prompt,
        eda=eda,
        quality=quality,
        history=None,
        model_name=model_name,
    )


def _rule_based_answer(
    question: str,
    dataset_name: str,
    eda: Dict[str, Any],
    quality: Dict[str, Any],
) -> Dict[str, Any]:
    """Generate deterministic recommendations when a cloud AI provider has no API key."""
    q = question.lower()
    ov = eda.get("overview", {})
    issues = quality.get("issues", [])
    missing_cols = eda.get("missing_values", [])
    outliers = eda.get("outliers", [])
    strong_corrs = eda.get("correlations", {}).get("strong_pairs", [])
    score = quality.get("quality_score", 100)
    health = quality.get("health_status", "Good")

    sections: List[str] = []

    if any(k in q for k in ["missing", "null", "empty", "na"]):
        if not missing_cols:
            sections.append("No missing values were detected in any column of this dataset.")
        else:
            details = ", ".join(f"{m['column']} ({m['missing_percentage']}%)" for m in missing_cols[:10])
            sections.append(f"Columns with missing values: {details}.")

    if any(k in q for k in ["outlier", "extreme", "anomaly", "anomalies"]):
        if not outliers:
            sections.append("No significant statistical outliers (IQR or Z-score) were detected in numeric columns.")
        else:
            details = ", ".join(f"{o['column']} ({o['iqr_outliers']} rows, {o['iqr_percentage']}%)" for o in outliers[:8])
            sections.append(f"Columns containing outliers: {details}.")

    if any(k in q for k in ["correlat", "relation", "collinear", "feature"]):
        if not strong_corrs:
            sections.append("No strong linear correlations (|r| >= 0.6) were found among numeric features.")
        else:
            details = "; ".join(f"{c['pair']} (r={c['correlation']})" for c in strong_corrs[:8])
            sections.append(f"Highly correlated feature pairs: {details}.")

    if not sections or any(k in q for k in ["problem", "issue", "summary", "improve", "preprocess", "clean", "health"]):
        top_issues = issues[:5]
        issue_summary = (
            "\n".join(
                f"• [{i['severity']}] {i['issue_name']} ({i['affected_column']}): "
                f"{i['affected_records']} records ({i['affected_percentage']}%) — {i['suggested_solution']}"
                for i in top_issues
            )
            if top_issues
            else "• No critical data quality issues detected."
        )
        recs = "\n".join(f"• {r}" for r in quality.get("recommendations", []))
        sections.insert(
            0,
            f"DataDoctor Health Summary for '{dataset_name}' ({ov.get('total_rows', 0):,} rows × {ov.get('total_columns', 0)} cols):\n"
            f"Quality Score: {score}/100 ({health})\n\n"
            f"Top Findings:\n{issue_summary}\n\n"
            f"Recommended Actions:\n{recs}",
        )

    return {
        "answer": "\n\n".join(sections),
        "mode": "rule-based",
        "provider": "rule-based",
        "model": "datadoctor-rules-v1",
        "privacy_note": "Metadata-only analysis; zero raw dataset rows transmitted.",
    }


def ask_dataset_assistant(
    dataset_name: str,
    question: str,
    eda: Dict[str, Any],
    quality: Dict[str, Any],
    provider_name: Optional[str] = None,
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
) -> Dict[str, Any]:
    """Synchronous helper kept for report generation and optional cloud providers."""
    settings = get_settings()
    resolved_provider = (provider_name or settings.AI_PROVIDER or settings.DEFAULT_AI_PROVIDER or "ollama").lower().strip()
    resolved_model = model_name or (
        settings.OLLAMA_MODEL if resolved_provider == "ollama" else settings.DEFAULT_AI_MODEL
    ) or DEFAULT_MODELS.get(resolved_provider, "")

    env_keys = {
        "openai": settings.OPENAI_API_KEY,
        "gemini": settings.GEMINI_API_KEY,
        "groq": settings.GROQ_API_KEY,
        "claude": settings.ANTHROPIC_API_KEY,
    }
    resolved_key = api_key or env_keys.get(resolved_provider, "")

    if resolved_provider != "ollama" and not resolved_key:
        fallback = _rule_based_answer(question, dataset_name, eda, quality)
        fallback["fallback_reason"] = f"No API key configured for '{resolved_provider}'. Showing rule-based DataDoctor analysis."
        return fallback

    snapshot = _build_privacy_safe_snapshot(dataset_name, eda, quality)
    system_prompt = (
        "You are DataDoctor AI ('Your Intelligent Data Health Assistant'), a senior data scientist and data quality engineer. "
        "You are given ONLY statistical summaries and metadata (never raw dataset rows). "
        "Provide clear, structured, actionable answers grounded strictly in the provided statistics."
    )
    user_prompt = f"=== Dataset Metadata Snapshot ===\n{snapshot}\n\n=== User Question ===\n{question}"

    try:
        provider = get_provider(
            ai_provider=resolved_provider,
            ai_model=resolved_model or None,
            api_key=resolved_key or None,
        )
        raw_reply = provider._call_with_raw_prompts(system_prompt, user_prompt)
        if not raw_reply or raw_reply.startswith("⚠️"):
            fallback = _rule_based_answer(question, dataset_name, eda, quality)
            fallback["fallback_reason"] = raw_reply or "AI provider unavailable; using rule-based fallback."
            return fallback

        return {
            "answer": raw_reply,
            "mode": "ai",
            "provider": resolved_provider,
            "model": resolved_model or DEFAULT_MODELS.get(resolved_provider, "default"),
            "privacy_note": "Metadata-only AI request; raw dataset rows were never transmitted.",
        }
    except Exception as exc:
        fallback = _rule_based_answer(question, dataset_name, eda, quality)
        fallback["fallback_reason"] = f"AI provider error ({exc}); using rule-based fallback."
        return fallback


def generate_summary_recommendations(
    dataset_name: str,
    eda: Dict[str, Any],
    quality: Dict[str, Any],
    provider_name: Optional[str] = None,
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
) -> Dict[str, Any]:
    return ask_dataset_assistant(
        dataset_name=dataset_name,
        question=(
            "Provide a concise health summary, key data quality issues, preprocessing steps, "
            "and recommended visualizations for this dataset."
        ),
        eda=eda,
        quality=quality,
        provider_name=provider_name,
        model_name=model_name,
        api_key=api_key,
    )
