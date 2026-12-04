from pathlib import Path
from typing import Any, Dict, Tuple
import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from datadoctor.ml.classification import classification_report
from datadoctor.ml.diagnostics import diagnose
from datadoctor.ml.regression import regression_report
from ..database import get_db
from ..models.dataset import (
    ClassificationDiagnosticsRequest,
    FitDiagnosticsRequest,
    RegressionDiagnosticsRequest,
)
from ..utils.file_handler import load_dataframe
from ..utils.security import get_current_user
from ..utils.validators import sanitize_for_json
from .datasets import get_owned_dataset

router = APIRouter(prefix="/api/diagnostics", tags=["ML Diagnostics"])


async def _resolve_vectors(
    y_true: Any,
    y_pred: Any,
    dataset_id: str | None,
    actual_col: str | None,
    pred_col: str | None,
    user_id: str,
    db: AsyncIOMotorDatabase,
) -> Tuple[list, list]:
    if y_true is not None and y_pred is not None:
        if len(y_true) == 0 or len(y_true) != len(y_pred):
            raise HTTPException(status_code=400, detail="y_true and y_pred must be non-empty and equal length.")
        return list(y_true), list(y_pred)

    if dataset_id and actual_col and pred_col:
        doc = await get_owned_dataset(dataset_id, user_id, db)
        df = load_dataframe(Path(doc["file_path"]), doc["file_format"])
        if actual_col not in df.columns or pred_col not in df.columns:
            raise HTTPException(status_code=400, detail="Selected actual or prediction column not found.")
        sub = df[[actual_col, pred_col]].dropna()
        if sub.empty:
            raise HTTPException(status_code=400, detail="No valid non-null pairs found in selected columns.")
        return sub[actual_col].tolist(), sub[pred_col].tolist()

    raise HTTPException(
        status_code=400,
        detail="Provide either (y_true and y_pred) or (dataset_id, actual_col, and pred_col).",
    )


@router.post("/classification")
async def evaluate_classification(
    payload: ClassificationDiagnosticsRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    y_t, y_p = await _resolve_vectors(
        payload.y_true,
        payload.y_pred,
        payload.dataset_id,
        payload.actual_col,
        payload.pred_col,
        current_user["id"],
        db,
    )
    metrics = classification_report(y_t, y_p, average=payload.average)
    fit = None
    if payload.train_score is not None and payload.test_score is not None:
        fit = diagnose(payload.train_score, payload.test_score, metric_name="Accuracy")

    return sanitize_for_json({"metrics": metrics, "fit_diagnosis": fit, "sample_count": len(y_t)})


@router.post("/regression")
async def evaluate_regression(
    payload: RegressionDiagnosticsRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    y_t, y_p = await _resolve_vectors(
        payload.y_true,
        payload.y_pred,
        payload.dataset_id,
        payload.actual_col,
        payload.pred_col,
        current_user["id"],
        db,
    )
    try:
        y_t_num = [float(v) for v in y_t]
        y_p_num = [float(v) for v in y_p]
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Regression diagnostics require numeric values.") from exc

    metrics = regression_report(y_t_num, y_p_num)
    residuals = (np.array(y_t_num) - np.array(y_p_num)).tolist()

    fit = None
    if payload.train_score is not None and payload.test_score is not None:
        fit = diagnose(payload.train_score, payload.test_score, metric_name="R2 Score")

    return sanitize_for_json({
        "metrics": metrics,
        "fit_diagnosis": fit,
        "sample_count": len(y_t_num),
        "residuals_sample": residuals[:200],
        "actual_vs_pred": [
            {"actual": round(a, 4), "predicted": round(p, 4)}
            for a, p in list(zip(y_t_num, y_p_num))[:200]
        ],
    })


@router.post("/fit")
async def evaluate_model_fit(
    payload: FitDiagnosticsRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return sanitize_for_json(diagnose(payload.train_score, payload.test_score, payload.metric_name))
