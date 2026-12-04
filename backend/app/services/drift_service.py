"""Train/Test Distribution Drift Detection Service for DataDoctor AI."""
from __future__ import annotations

import math
from typing import Any, Dict, List
import numpy as np
import pandas as pd
from scipy import stats

from ..utils.validators import sanitize_for_json


def _jensen_shannon_divergence(p_counts: Dict[str, int], q_counts: Dict[str, int]) -> float:
    all_keys = set(p_counts) | set(q_counts)
    p_total = sum(p_counts.values()) or 1
    q_total = sum(q_counts.values()) or 1

    p_dist = {k: p_counts.get(k, 0) / p_total for k in all_keys}
    q_dist = {k: q_counts.get(k, 0) / q_total for k in all_keys}
    m_dist = {k: (p_dist[k] + q_dist[k]) / 2.0 for k in all_keys}

    def _kl(a: Dict[str, float], m: Dict[str, float]) -> float:
        total = 0.0
        for k, val in a.items():
            if val > 0 and m[k] > 0:
                total += val * math.log2(val / m[k])
        return total

    return float(0.5 * _kl(p_dist, m_dist) + 0.5 * _kl(q_dist, m_dist))


def compare_datasets(
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    threshold: float = 0.1,
) -> Dict[str, Any]:
    shared_cols = [str(c) for c in train_df.columns if c in test_df.columns]
    train_only = [str(c) for c in train_df.columns if c not in test_df.columns]
    test_only = [str(c) for c in test_df.columns if c not in train_df.columns]

    feature_reports: List[Dict[str, Any]] = []
    affected_features: List[Dict[str, Any]] = []
    drift_intensities: List[float] = []

    for col in shared_cols:
        tr_series = train_df[col]
        te_series = test_df[col]

        tr_miss_pct = round(float(tr_series.isna().mean() * 100), 2) if len(train_df) > 0 else 0.0
        te_miss_pct = round(float(te_series.isna().mean() * 100), 2) if len(test_df) > 0 else 0.0
        miss_diff_pct = round(abs(tr_miss_pct - te_miss_pct), 2)

        is_num = pd.api.types.is_numeric_dtype(tr_series) and pd.api.types.is_numeric_dtype(te_series)

        if is_num:
            tr_clean = pd.to_numeric(tr_series, errors="coerce").dropna()
            te_clean = pd.to_numeric(te_series, errors="coerce").dropna()
            if len(tr_clean) == 0 or len(te_clean) == 0:
                continue

            tr_mean, te_mean = float(tr_clean.mean()), float(te_clean.mean())
            tr_std, te_std = float(tr_clean.std(ddof=1) or 0.0), float(te_clean.std(ddof=1) or 0.0)
            tr_med, te_med = float(tr_clean.median()), float(te_clean.median())

            mean_shift = abs(tr_mean - te_mean) / (abs(tr_mean) + 1e-9)
            std_shift = abs(tr_std - te_std) / (abs(tr_std) + 1e-9)
            ks_stat, ks_p = stats.ks_2samp(tr_clean.to_numpy(), te_clean.to_numpy())

            drifted = bool(mean_shift > 0.15 or std_shift > 0.25 or ks_p < 0.05 or miss_diff_pct > 10.0)
            score_val = min(1.0, max(float(ks_stat), min(mean_shift, 1.0)))
            drift_intensities.append(score_val)

            if not drifted:
                severity = "Low"
            elif ks_stat >= 0.35 or mean_shift >= 0.30 or miss_diff_pct >= 20.0:
                severity = "High"
            else:
                severity = "Medium"

            reasons = []
            actions = []
            if mean_shift > 0.15:
                reasons.append(f"Mean shifted by {round(mean_shift * 100, 1)}% ({round(tr_mean, 3)} -> {round(te_mean, 3)}).")
            if std_shift > 0.25:
                reasons.append(f"Spread (std) changed by {round(std_shift * 100, 1)}%.")
            if ks_p < 0.05:
                reasons.append(f"Kolmogorov-Smirnov test indicates distribution divergence (KS={round(float(ks_stat), 3)}, p={round(float(ks_p), 4)}).")
            if miss_diff_pct > 10.0:
                reasons.append(f"Missing rate changed from {tr_miss_pct}% to {te_miss_pct}%.")

            if drifted:
                actions.append("Inspect upstream data collection or feature pipeline for shift.")
                actions.append("Consider re-weighting samples or retraining on recent labeled data.")

            entry = {
                "column": col,
                "type": "numeric",
                "drifted": drifted,
                "severity": severity,
                "drift_metric": round(float(ks_stat), 4),
                "drift_metric_name": "KS Statistic",
                "p_value": round(float(ks_p), 4),
                "train_missing_pct": tr_miss_pct,
                "test_missing_pct": te_miss_pct,
                "missing_diff_pct": miss_diff_pct,
                "train_stats": {"mean": round(tr_mean, 4), "std": round(tr_std, 4), "median": round(tr_med, 4), "min": round(float(tr_clean.min()), 4), "max": round(float(tr_clean.max()), 4)},
                "test_stats": {"mean": round(te_mean, 4), "std": round(te_std, 4), "median": round(te_med, 4), "min": round(float(te_clean.min()), 4), "max": round(float(te_clean.max()), 4)},
                "possible_reasons": reasons,
                "recommended_actions": actions,
            }
        else:
            tr_counts = tr_series.fillna("Missing").astype(str).value_counts().to_dict()
            te_counts = te_series.fillna("Missing").astype(str).value_counts().to_dict()
            jsd = _jensen_shannon_divergence(tr_counts, te_counts)

            drifted = bool(jsd > threshold or miss_diff_pct > 10.0)
            drift_intensities.append(min(1.0, jsd))

            if not drifted:
                severity = "Low"
            elif jsd > max(0.3, threshold * 2) or miss_diff_pct >= 20.0:
                severity = "High"
            else:
                severity = "Medium"

            tr_top = max(tr_counts, key=tr_counts.get) if tr_counts else "N/A"
            te_top = max(te_counts, key=te_counts.get) if te_counts else "N/A"

            reasons = []
            actions = []
            if jsd > threshold:
                reasons.append(f"Jensen-Shannon divergence ({round(jsd, 4)}) exceeds threshold ({threshold}).")
            if tr_top != te_top:
                reasons.append(f"Dominant category shifted from '{tr_top}' to '{te_top}'.")
            if miss_diff_pct > 10.0:
                reasons.append(f"Missing rate changed from {tr_miss_pct}% to {te_miss_pct}%.")

            if drifted:
                actions.append("Check for unseen categories or encoding mismatches between train and test.")
                actions.append("Apply stratified sampling or update category encoders.")

            entry = {
                "column": col,
                "type": "categorical",
                "drifted": drifted,
                "severity": severity,
                "drift_metric": round(jsd, 4),
                "drift_metric_name": "JS Divergence",
                "p_value": None,
                "train_missing_pct": tr_miss_pct,
                "test_missing_pct": te_miss_pct,
                "missing_diff_pct": miss_diff_pct,
                "train_stats": {"top_category": tr_top, "unique_count": len(tr_counts)},
                "test_stats": {"top_category": te_top, "unique_count": len(te_counts)},
                "possible_reasons": reasons,
                "recommended_actions": actions,
            }

        feature_reports.append(entry)
        if drifted:
            affected_features.append(entry)

    overall_drift_score = round(float(np.mean(drift_intensities) * 100), 1) if drift_intensities else 0.0
    if len(affected_features) == 0:
        overall_severity = "None"
    elif overall_drift_score >= 35 or any(f["severity"] == "High" for f in affected_features):
        overall_severity = "High"
    elif overall_drift_score >= 15:
        overall_severity = "Medium"
    else:
        overall_severity = "Low"

    return sanitize_for_json({
        "drift_score": overall_drift_score,
        "overall_severity": overall_severity,
        "train_shape": {"rows": len(train_df), "columns": len(train_df.columns)},
        "test_shape": {"rows": len(test_df), "columns": len(test_df.columns)},
        "shared_columns_count": len(shared_cols),
        "train_only_columns": train_only,
        "test_only_columns": test_only,
        "affected_features_count": len(affected_features),
        "affected_features": affected_features,
        "all_features": feature_reports,
    })
