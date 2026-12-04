from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from ..database import get_db
from ..models.audit import log_audit
from ..services.eda_service import run_eda
from ..services.quality_service import inspect_data_quality
from ..utils.file_handler import load_dataframe
from ..utils.security import get_current_user
from .datasets import get_owned_dataset

router = APIRouter(prefix="/api/analysis", tags=["Analysis & Quality"])


async def _run_and_persist_analysis(
    doc: Dict[str, Any],
    user_id: str,
    db: AsyncIOMotorDatabase,
) -> Dict[str, Any]:
    df = load_dataframe(Path(doc["file_path"]), doc["file_format"])
    eda_result = run_eda(df)
    quality_result = inspect_data_quality(df, eda_result)
    now = datetime.now(timezone.utc)

    report_doc = {
        "user_id": ObjectId(user_id),
        "dataset_id": doc["_id"],
        "dataset_name": doc["original_filename"],
        "dataset_summary": eda_result["overview"],
        "eda": eda_result,
        "quality_score": quality_result["quality_score"],
        "health_status": quality_result["health_status"],
        "quality_report": quality_result,
        "missing_values": eda_result["missing_values"],
        "duplicates": eda_result["duplicates"],
        "outliers": eda_result["outliers"],
        "correlations": eda_result["correlations"],
        "recommendations": quality_result["recommendations"],
        "created_at": now,
    }
    res = await db.analysis_reports.insert_one(report_doc)
    await db.datasets.update_one(
        {"_id": doc["_id"]},
        {
            "$set": {
                "analysis_status": "completed",
                "quality_score": quality_result["quality_score"],
                "issues_count": quality_result["total_issues"],
                "last_analyzed_at": now,
            }
        },
    )

    await log_audit(
        db,
        user_id,
        "ANALYZE",
        dataset_id=str(doc["_id"]),
        dataset_name=doc["original_filename"],
        details={
            "quality_score": quality_result["quality_score"],
            "health_status": quality_result["health_status"],
            "issues_count": quality_result["total_issues"],
        },
    )

    return {
        "report_id": str(res.inserted_id),
        "dataset_id": str(doc["_id"]),
        "dataset_name": doc["original_filename"],
        "created_at": now.isoformat(),
        "eda": eda_result,
        "quality": quality_result,
    }


@router.post("/{dataset_id}")
async def run_dataset_analysis(
    dataset_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    doc = await get_owned_dataset(dataset_id, current_user["id"], db)
    return await _run_and_persist_analysis(doc, current_user["id"], db)


@router.get("/{dataset_id}")
async def get_dataset_analysis(
    dataset_id: str,
    auto_run: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    doc = await get_owned_dataset(dataset_id, current_user["id"], db)
    report = await db.analysis_reports.find_one(
        {"dataset_id": doc["_id"], "user_id": ObjectId(current_user["id"])},
        sort=[("created_at", -1)],
    )
    if not report:
        if auto_run:
            return await _run_and_persist_analysis(doc, current_user["id"], db)
        raise HTTPException(status_code=404, detail="Analysis report not found. Run analysis first.")

    return {
        "report_id": str(report["_id"]),
        "dataset_id": dataset_id,
        "dataset_name": doc["original_filename"],
        "created_at": report["created_at"].isoformat(),
        "eda": report["eda"],
        "quality": report["quality_report"],
    }


@router.get("/{dataset_id}/quality")
async def get_dataset_quality(
    dataset_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    analysis = await get_dataset_analysis(dataset_id, auto_run=True, current_user=current_user, db=db)
    return {
        "dataset_id": dataset_id,
        "dataset_name": analysis["dataset_name"],
        "quality": analysis["quality"],
    }
