import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from motor.motor_asyncio import AsyncIOMotorDatabase

from ..config import get_settings
from ..database import get_db
from ..models.audit import log_audit
from ..models.dataset import CleaningOptionsRequest
from ..services.cleaning_service import execute_cleaning
from ..services.eda_service import run_eda
from ..services.quality_service import inspect_data_quality
from ..utils.file_handler import load_dataframe
from ..utils.security import get_current_user
from ..utils.validators import ensure_safe_path
from .datasets import get_owned_dataset

router = APIRouter(prefix="/api/cleaning", tags=["Data Cleaning"])


@router.post("/{dataset_id}")
async def clean_dataset(
    dataset_id: str,
    options: CleaningOptionsRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    settings = get_settings()
    doc = await get_owned_dataset(dataset_id, current_user["id"], db)
    original_df = load_dataframe(Path(doc["file_path"]), doc["file_format"])

    cleaned_df, summary = execute_cleaning(original_df, options)

    # Calculate post-cleaning quality score for comparison
    cleaned_eda = run_eda(cleaned_df)
    cleaned_quality = inspect_data_quality(cleaned_df, cleaned_eda)
    summary["post_cleaning_quality_score"] = cleaned_quality["quality_score"]
    summary["post_cleaning_health_status"] = cleaned_quality["health_status"]

    if options.preview_only:
        return summary

    # Save cleaned dataset while strictly preserving the original uploaded file
    user_clean_dir = ensure_safe_path(settings.CLEANED_DIR, settings.CLEANED_DIR / current_user["id"])
    user_clean_dir.mkdir(parents=True, exist_ok=True)
    clean_filename = f"{dataset_id}_{uuid.uuid4().hex[:8]}_cleaned.csv"
    cleaned_path = ensure_safe_path(user_clean_dir, user_clean_dir / clean_filename)
    cleaned_df.to_csv(cleaned_path, index=False)

    now = datetime.now(timezone.utc)
    job_doc = {
        "user_id": ObjectId(current_user["id"]),
        "dataset_id": doc["_id"],
        "dataset_name": doc["original_filename"],
        "cleaning_operations": options.model_dump(),
        "changes_log": summary["changes_log"],
        "before": summary["before"],
        "after": summary["after"],
        "post_cleaning_quality_score": cleaned_quality["quality_score"],
        "original_file_path": doc["file_path"],
        "cleaned_file_path": str(cleaned_path),
        "created_at": now,
    }
    res = await db.cleaning_jobs.insert_one(job_doc)

    await db.datasets.update_one(
        {"_id": doc["_id"]},
        {
            "$set": {
                "cleaned_file_path": str(cleaned_path),
                "cleaning_status": "cleaned",
                "last_cleaned_at": now,
            }
        },
    )

    await log_audit(
        db,
        current_user["id"],
        "CLEAN",
        dataset_id=dataset_id,
        dataset_name=doc["original_filename"],
        details={
            "changes_count": summary["changes_count"],
            "before_rows": summary["before"]["rows"],
            "after_rows": summary["after"]["rows"],
            "post_cleaning_quality_score": cleaned_quality["quality_score"],
        },
    )

    summary["job_id"] = str(res.inserted_id)
    summary["cleaned_filename"] = clean_filename
    return summary


@router.get("/{dataset_id}/history")
async def get_cleaning_history(
    dataset_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    doc = await get_owned_dataset(dataset_id, current_user["id"], db)
    cursor = db.cleaning_jobs.find(
        {"dataset_id": doc["_id"], "user_id": ObjectId(current_user["id"])}
    ).sort("created_at", -1)
    jobs = await cursor.to_list(length=50)
    return [
        {
            "id": str(j["_id"]),
            "dataset_id": dataset_id,
            "dataset_name": j.get("dataset_name", doc["original_filename"]),
            "cleaning_operations": j.get("cleaning_operations", {}),
            "changes_log": j.get("changes_log", []),
            "before": j.get("before", {}),
            "after": j.get("after", {}),
            "post_cleaning_quality_score": j.get("post_cleaning_quality_score"),
            "created_at": j["created_at"].isoformat(),
        }
        for j in jobs
    ]


@router.get("/{dataset_id}/download")
async def download_cleaned_dataset(
    dataset_id: str,
    format: str = Query("csv", pattern="^(csv|xlsx)$"),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    settings = get_settings()
    doc = await get_owned_dataset(dataset_id, current_user["id"], db)
    cleaned_path_str = doc.get("cleaned_file_path")
    if not cleaned_path_str:
        raise HTTPException(
            status_code=404,
            detail="No cleaned version found for this dataset. Run data cleaning first.",
        )

    cleaned_path = ensure_safe_path(settings.CLEANED_DIR, Path(cleaned_path_str))
    if not cleaned_path.exists():
        raise HTTPException(status_code=404, detail="Cleaned file is missing from storage.")

    stem = Path(doc["original_filename"]).stem
    if format == "xlsx":
        df = load_dataframe(cleaned_path, "csv")
        xlsx_path = cleaned_path.with_suffix(".xlsx")
        df.to_excel(xlsx_path, index=False, engine="openpyxl")
        return FileResponse(
            path=str(xlsx_path),
            filename=f"{stem}_cleaned.xlsx",
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    return FileResponse(
        path=str(cleaned_path),
        filename=f"{stem}_cleaned.csv",
        media_type="text/csv",
    )
