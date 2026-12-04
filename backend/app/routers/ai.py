from typing import Any, Dict, List, Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel, Field

from datadoctor.ai.factory import DEFAULT_MODELS
from ..config import get_settings
from ..database import get_db
from ..models.audit import log_audit
from ..models.dataset import AIAskRequest
from ..services.ai_service import (
    OllamaConnectionError,
    OllamaModelNotFoundError,
    OllamaServiceError,
    OllamaTimeoutError,
    ask_dataset_assistant,
    chat_with_dataset,
    check_model_availability,
    check_ollama_connection,
    generate_ai_response,
    get_dataset_recommendations,
)
from ..utils.security import get_current_user
from .analysis import get_dataset_analysis
from .datasets import get_owned_dataset

router = APIRouter(prefix="/api/ai", tags=["AI DataDoctor Assistant"])


class ChatMessageItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=4000)


class GeneralAIChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    history: List[ChatMessageItem] = Field(default_factory=list, max_length=20)
    model: Optional[str] = Field(None, max_length=100)


class DatasetAIChatRequest(BaseModel):
    dataset_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1, max_length=4000)
    history: List[ChatMessageItem] = Field(default_factory=list, max_length=20)
    model: Optional[str] = Field(None, max_length=100)


class DatasetRecommendationsRequest(BaseModel):
    dataset_id: str = Field(..., min_length=1)
    model: Optional[str] = Field(None, max_length=100)


class AIStatusResponse(BaseModel):
    status: Literal["CONNECTED", "DISCONNECTED", "MODEL NOT FOUND"]
    connected: bool
    model_available: bool
    provider: str
    model: str
    resolved_model: Optional[str] = None
    available_models: List[str] = []
    message: str


class AIChatResponse(BaseModel):
    answer: str
    mode: str
    provider: str
    model: str
    privacy_note: str
    dataset_id: Optional[str] = None
    dataset_name: Optional[str] = None
    fallback_reason: Optional[str] = None


def _raise_for_ollama_error(exc: Exception) -> None:
    if isinstance(exc, OllamaConnectionError):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    if isinstance(exc, OllamaModelNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, OllamaTimeoutError):
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail=str(exc))
    if isinstance(exc, OllamaServiceError):
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    if isinstance(exc, ValueError):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="An error occurred while communicating with the AI service.",
    )


@router.get("/status", response_model=AIStatusResponse)
async def get_ai_status(
    model: Optional[str] = None,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    info = await check_model_availability(model_name=model)
    return AIStatusResponse(
        status=info["status"],
        connected=info["connected"],
        model_available=info["model_available"],
        provider=info["provider"],
        model=info["model"],
        resolved_model=info["resolved_model"],
        available_models=info["available_models"],
        message=info["message"],
    )


@router.get("/models")
async def list_ollama_models(current_user: Dict[str, Any] = Depends(get_current_user)):
    settings = get_settings()
    conn = await check_ollama_connection()
    if not conn["connected"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=conn["error"] or "Ollama is not connected. Please start Ollama on your computer.",
        )
    return {
        "connected": True,
        "provider": settings.AI_PROVIDER,
        "configured_model": settings.OLLAMA_MODEL,
        "models": conn["models"],
        "model_details": conn["model_details"],
    }


@router.post("/chat", response_model=AIChatResponse)
async def general_ai_chat(
    payload: GeneralAIChatRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    system_prompt = (
        "You are DataDoctor AI ('Your Intelligent Data Health Assistant'), an expert data scientist, "
        "EDA specialist, and data quality engineer. Provide clear, structured, technically accurate answers "
        "about exploratory data analysis, data cleaning, statistics, machine learning, and visualization."
    )
    messages = [{"role": m.role, "content": m.content} for m in payload.history]
    messages.append({"role": "user", "content": payload.message.strip()})

    try:
        result = await generate_ai_response(
            messages=messages,
            model_name=payload.model,
            system_prompt=system_prompt,
        )
    except Exception as exc:
        _raise_for_ollama_error(exc)

    await log_audit(
        db,
        current_user["id"],
        "AI_ASK",
        details={"mode": result["mode"], "provider": result["provider"], "scope": "general_chat"},
    )
    return AIChatResponse(**result)


@router.post("/dataset-chat", response_model=AIChatResponse)
async def dataset_ai_chat(
    payload: DatasetAIChatRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    doc = await get_owned_dataset(payload.dataset_id, current_user["id"], db)
    analysis = await get_dataset_analysis(payload.dataset_id, auto_run=True, current_user=current_user, db=db)

    history_list = [{"role": m.role, "content": m.content} for m in payload.history]
    try:
        result = await chat_with_dataset(
            dataset_name=doc["original_filename"],
            question=payload.message.strip(),
            eda=analysis["eda"],
            quality=analysis["quality"],
            history=history_list,
            model_name=payload.model,
        )
    except Exception as exc:
        _raise_for_ollama_error(exc)

    await log_audit(
        db,
        current_user["id"],
        "AI_ASK",
        dataset_id=payload.dataset_id,
        dataset_name=doc["original_filename"],
        details={"mode": result["mode"], "provider": result["provider"], "scope": "dataset_chat"},
    )

    return AIChatResponse(
        dataset_id=payload.dataset_id,
        dataset_name=doc["original_filename"],
        **result,
    )


@router.post("/recommendations", response_model=AIChatResponse)
async def dataset_ai_recommendations(
    payload: DatasetRecommendationsRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    doc = await get_owned_dataset(payload.dataset_id, current_user["id"], db)
    analysis = await get_dataset_analysis(payload.dataset_id, auto_run=True, current_user=current_user, db=db)

    try:
        result = await get_dataset_recommendations(
            dataset_name=doc["original_filename"],
            eda=analysis["eda"],
            quality=analysis["quality"],
            model_name=payload.model,
        )
    except Exception as exc:
        _raise_for_ollama_error(exc)

    await log_audit(
        db,
        current_user["id"],
        "AI_ASK",
        dataset_id=payload.dataset_id,
        dataset_name=doc["original_filename"],
        details={"mode": result["mode"], "provider": result["provider"], "scope": "recommendations"},
    )

    return AIChatResponse(
        dataset_id=payload.dataset_id,
        dataset_name=doc["original_filename"],
        **result,
    )


@router.get("/providers")
async def list_ai_providers(current_user: Dict[str, Any] = Depends(get_current_user)):
    settings = get_settings()
    return {
        "providers": [
            {"id": "ollama", "name": "Ollama (Local & Private)", "requires_key": False, "default_model": settings.OLLAMA_MODEL},
            {"id": "gemini", "name": "Google Gemini", "requires_key": True, "default_model": DEFAULT_MODELS["gemini"]},
            {"id": "openai", "name": "OpenAI", "requires_key": True, "default_model": DEFAULT_MODELS["openai"]},
            {"id": "groq", "name": "Groq", "requires_key": True, "default_model": DEFAULT_MODELS["groq"]},
            {"id": "claude", "name": "Anthropic Claude", "requires_key": True, "default_model": DEFAULT_MODELS["claude"]},
        ],
        "user_default_provider": current_user.get("ai_provider", settings.AI_PROVIDER),
        "user_default_model": current_user.get("ai_model") or settings.OLLAMA_MODEL,
        "has_saved_key": bool(current_user.get("ai_api_key")),
    }


@router.post("/ask")
async def ask_ai(
    payload: AIAskRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    settings = get_settings()
    doc = await get_owned_dataset(payload.dataset_id, current_user["id"], db)
    analysis = await get_dataset_analysis(payload.dataset_id, auto_run=True, current_user=current_user, db=db)

    provider = (payload.provider or current_user.get("ai_provider") or settings.AI_PROVIDER).lower().strip()
    model = payload.model or current_user.get("ai_model")
    api_key = payload.api_key or current_user.get("ai_api_key")

    if provider == "ollama":
        try:
            result = await chat_with_dataset(
                dataset_name=doc["original_filename"],
                question=payload.question,
                eda=analysis["eda"],
                quality=analysis["quality"],
                model_name=model,
            )
        except Exception as exc:
            _raise_for_ollama_error(exc)
    else:
        result = ask_dataset_assistant(
            dataset_name=doc["original_filename"],
            question=payload.question,
            eda=analysis["eda"],
            quality=analysis["quality"],
            provider_name=provider,
            model_name=model,
            api_key=api_key,
        )

    await log_audit(
        db,
        current_user["id"],
        "AI_ASK",
        dataset_id=payload.dataset_id,
        dataset_name=doc["original_filename"],
        details={"mode": result["mode"], "provider": result["provider"]},
    )

    return {
        "dataset_id": payload.dataset_id,
        "dataset_name": doc["original_filename"],
        "question": payload.question,
        **result,
    }
