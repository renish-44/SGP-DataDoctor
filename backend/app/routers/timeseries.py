from pathlib import Path
from typing import Any, Dict, List
import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from ..database import get_db
from ..models.audit import log_audit
from ..models.dataset import TimeSeriesProfileRequest
from ..utils.file_handler import load_dataframe
from ..utils.security import get_current_user
from ..utils.validators import sanitize_for_json
from .datasets import get_owned_dataset

router = APIRouter(prefix="/api/timeseries", tags=["Time-Series Profiling"])


def _classify_frequency(median_delta: pd.Timedelta) -> str:
    seconds = median_delta.total_seconds()
    if seconds <= 0:
        return "irregular"
    if seconds <= 3600 * 1.5:
        return "hourly"
    if seconds <= 86400 * 1.5:
        return "daily"
    if seconds <= 86400 * 8:
        return "weekly"
    if seconds <= 86400 * 35:
        return "monthly"
    return "custom"


@router.get("/{dataset_id}/columns")
async def detect_timeseries_columns(
    dataset_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    doc = await get_owned_dataset(dataset_id, current_user["id"], db)
    df = load_dataframe(Path(doc["file_path"]), doc["file_format"])

    date_candidates: List[str] = []
    numeric_cols: List[str] = df.select_dtypes(include=[np.number]).columns.astype(str).tolist()

    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            date_candidates.append(str(col))
        elif pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_string_dtype(df[col]):
            sample = df[col].dropna().astype(str).head(30)
            if len(sample) > 0:
                parsed = pd.to_datetime(sample, errors="coerce", format="mixed")
                if parsed.notna().mean() >= 0.7:
                    date_candidates.append(str(col))

    return {
        "dataset_id": dataset_id,
        "date_candidates": date_candidates,
        "all_columns": [str(c) for c in df.columns],
        "numeric_columns": numeric_cols,
    }


@router.post("/profile")
async def profile_timeseries(
    payload: TimeSeriesProfileRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    doc = await get_owned_dataset(payload.dataset_id, current_user["id"], db)
    df = load_dataframe(Path(doc["file_path"]), doc["file_format"])

    if payload.date_col not in df.columns:
        raise HTTPException(status_code=400, detail=f"Date column '{payload.date_col}' not found.")

    work_df = df.copy()
    work_df["_parsed_date"] = pd.to_datetime(work_df[payload.date_col], errors="coerce", format="mixed")
    invalid_dates = int(work_df["_parsed_date"].isna().sum())
    work_df = work_df.dropna(subset=["_parsed_date"]).sort_values("_parsed_date").reset_index(drop=True)

    if len(work_df) < 2:
        raise HTTPException(status_code=400, detail="Not enough valid datetime records (need at least 2).")

    diffs = work_df["_parsed_date"].diff().dropna()
    positive_diffs = diffs[diffs > pd.Timedelta(0)]
    if len(positive_diffs) == 0:
        raise HTTPException(status_code=400, detail="All timestamps are identical; cannot infer time interval.")

    inferred_delta = positive_diffs.mode().iloc[0] if not positive_diffs.mode().empty else positive_diffs.median()
    frequency_label = _classify_frequency(inferred_delta)

    # Identify time gaps (> 1.5x inferred interval)
    gap_threshold = inferred_delta * 1.5
    gaps: List[Dict[str, Any]] = []
    for idx in range(1, len(work_df)):
        delta = work_df.loc[idx, "_parsed_date"] - work_df.loc[idx - 1, "_parsed_date"]
        if delta > gap_threshold:
            gaps.append({
                "from": work_df.loc[idx - 1, "_parsed_date"].isoformat(),
                "to": work_df.loc[idx, "_parsed_date"].isoformat(),
                "gap_duration": str(delta),
                "missing_periods_estimate": max(1, int(round(delta / inferred_delta)) - 1),
            })

    start_date = work_df["_parsed_date"].iloc[0]
    end_date = work_df["_parsed_date"].iloc[-1]

    result: Dict[str, Any] = {
        "dataset_id": payload.dataset_id,
        "dataset_name": doc["original_filename"],
        "date_column": payload.date_col,
        "total_valid_records": int(len(work_df)),
        "invalid_or_missing_dates": invalid_dates,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "duration": str(end_date - start_date),
        "inferred_interval": str(inferred_delta),
        "frequency_label": frequency_label,
        "gap_count": len(gaps),
        "gaps": gaps[:25],
    }

    series_points: List[Dict[str, Any]] = []
    if payload.value_col:
        if payload.value_col not in work_df.columns:
            raise HTTPException(status_code=400, detail=f"Value column '{payload.value_col}' not found.")
        val_series = pd.to_numeric(work_df[payload.value_col], errors="coerce")
        valid_mask = val_series.notna()
        valid_vals = val_series[valid_mask]
        if len(valid_vals) >= 2:
            x = np.arange(len(valid_vals))
            slope = float(np.polyfit(x, valid_vals.to_numpy(), 1)[0])
            pct_change = (
                ((float(valid_vals.iloc[-1]) - float(valid_vals.iloc[0])) / (abs(float(valid_vals.iloc[0])) + 1e-9)) * 100
            )
            if abs(pct_change) < 2.0 and abs(slope) < 1e-6:
                trend = "stable"
            elif slope > 0:
                trend = "upward"
            else:
                trend = "downward"

            result["value_column"] = payload.value_col
            result["trend"] = trend
            result["trend_slope"] = round(slope, 6)
            result["start_value"] = round(float(valid_vals.iloc[0]), 4)
            result["end_value"] = round(float(valid_vals.iloc[-1]), 4)
            result["mean_value"] = round(float(valid_vals.mean()), 4)
            result["min_value"] = round(float(valid_vals.min()), 4)
            result["max_value"] = round(float(valid_vals.max()), 4)

            plot_df = work_df.loc[valid_mask, ["_parsed_date"]].copy()
            plot_df["value"] = valid_vals.values
            if len(plot_df) > 1000:
                plot_df = plot_df.iloc[:: max(1, len(plot_df) // 1000)]
            series_points = [
                {"date": r["_parsed_date"].isoformat(), "value": round(float(r["value"]), 4)}
                for _, r in plot_df.iterrows()
            ]
    else:
        counts = work_df.groupby("_parsed_date").size().reset_index(name="count")
        if len(counts) > 1000:
            counts = counts.iloc[:: max(1, len(counts) // 1000)]
        series_points = [
            {"date": r["_parsed_date"].isoformat(), "value": int(r["count"])}
            for _, r in counts.iterrows()
        ]

    result["series"] = series_points

    await log_audit(
        db,
        current_user["id"],
        "TIMESERIES_PROFILE",
        dataset_id=payload.dataset_id,
        dataset_name=doc["original_filename"],
        details={"date_col": payload.date_col, "frequency": frequency_label, "gaps": len(gaps)},
    )

    return sanitize_for_json(result)
