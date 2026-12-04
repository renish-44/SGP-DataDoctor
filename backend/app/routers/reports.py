from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from motor.motor_asyncio import AsyncIOMotorDatabase

from ..config import get_settings
from ..database import get_db
from ..models.audit import log_audit
from ..models.report import ReportGenerateRequest, ReportMetadata
from ..services.ai_service import generate_summary_recommendations
from ..services.report_service import generate_report_file
from ..utils.file_handler import load_dataframe
from ..utils.security import get_current_user, parse_object_id
from ..utils.validators import ensure_safe_path
from .analysis import get_dataset_analysis
from .datasets import get_owned_dataset

router = APIRouter(prefix="/api/reports", tags=["Reports & Exports"])


@router.post("/{dataset_id}/generate", response_model=ReportMetadata)
async def generate_report(
    dataset_id: str,
    payload: ReportGenerateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    doc = await get_owned_dataset(dataset_id, current_user["id"], db)
    analysis = await get_dataset_analysis(dataset_id, auto_run=True, current_user=current_user, db=db)

    # Load cleaned dataset if available for cleaned exports; otherwise original
    if payload.format in ("cleaned_csv", "cleaned_xlsx") and doc.get("cleaned_file_path"):
        df = load_dataframe(Path(doc["cleaned_file_path"]), "csv")
    else:
        df = load_dataframe(Path(doc["file_path"]), doc["file_format"])

    jobs_cursor = db.cleaning_jobs.find(
        {"dataset_id": doc["_id"], "user_id": ObjectId(current_user["id"])}
    ).sort("created_at", -1)
    cleaning_jobs = await jobs_cursor.to_list(length=10)

    ai_text = None
    if payload.include_ai:
        ai_res = generate_summary_recommendations(
            dataset_name=doc["original_filename"],
            eda=analysis["eda"],
            quality=analysis["quality"],
            provider_name=current_user.get("ai_provider"),
            model_name=current_user.get("ai_model"),
            api_key=current_user.get("ai_api_key"),
        )
        ai_text = ai_res.get("answer")

    out_path, filename, size_bytes = generate_report_file(
        user_id=current_user["id"],
        dataset_name=doc["original_filename"],
        fmt=payload.format,
        df=df,
        eda=analysis["eda"],
        quality=analysis["quality"],
        cleaning_jobs=cleaning_jobs,
        ai_summary=ai_text,
    )

    now = datetime.now(timezone.utc)
    report_doc = {
        "user_id": ObjectId(current_user["id"]),
        "dataset_id": doc["_id"],
        "dataset_name": doc["original_filename"],
        "format": payload.format,
        "filename": filename,
        "file_path": str(out_path),
        "file_size_bytes": size_bytes,
        "quality_score": analysis["quality"].get("quality_score"),
        "created_at": now,
    }
    res = await db.reports.insert_one(report_doc)

    await log_audit(
        db,
        current_user["id"],
        "REPORT_GENERATE",
        dataset_id=dataset_id,
        dataset_name=doc["original_filename"],
        details={"format": payload.format, "filename": filename, "size_bytes": size_bytes},
    )

    return ReportMetadata(
        id=str(res.inserted_id),
        dataset_id=dataset_id,
        dataset_name=doc["original_filename"],
        format=payload.format,
        filename=filename,
        file_size_bytes=size_bytes,
        created_at=now,
        quality_score=report_doc["quality_score"],
    )


@router.get("/", response_model=List[ReportMetadata])
async def list_reports(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    cursor = db.reports.find({"user_id": ObjectId(current_user["id"])}).sort("created_at", -1)
    docs = await cursor.to_list(length=100)
    return [
        ReportMetadata(
            id=str(d["_id"]),
            dataset_id=str(d["dataset_id"]),
            dataset_name=d["dataset_name"],
            format=d["format"],
            filename=d["filename"],
            file_size_bytes=d.get("file_size_bytes", 0),
            created_at=d["created_at"],
            quality_score=d.get("quality_score"),
        )
        for d in docs
    ]


@router.get("/{report_id}/download")
async def download_report(
    report_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    settings = get_settings()
    r_oid = parse_object_id(report_id, "report ID")
    doc = await db.reports.find_one({"_id": r_oid, "user_id": ObjectId(current_user["id"])})
    if not doc:
        raise HTTPException(status_code=404, detail="Report not found.")

    path = ensure_safe_path(settings.REPORTS_DIR, Path(doc["file_path"]))
    if not path.exists():
        raise HTTPException(status_code=404, detail="Report file is missing from storage.")

    media_types = {
        "html": "text/html",
        "pdf": "application/pdf",
        "cleaned_csv": "text/csv",
        "cleaned_xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }
    return FileResponse(
        path=str(path),
        filename=doc["filename"],
        media_type=media_types.get(doc["format"], "application/octet-stream"),
    )
