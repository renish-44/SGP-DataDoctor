from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from motor.motor_asyncio import AsyncIOMotorDatabase

from ..config import get_settings
from ..database import get_db
from ..models.audit import log_audit
from ..models.dataset import DatasetSummaryItem
from ..utils.file_handler import load_dataframe, remove_file_safely, save_uploaded_dataset
from ..utils.security import get_current_user, parse_object_id
from ..utils.validators import ensure_safe_path, sanitize_for_json

router = APIRouter(prefix="/api/datasets", tags=["Datasets"])


def _serialize_dataset(doc: Dict[str, Any]) -> DatasetSummaryItem:
    return DatasetSummaryItem(
        id=str(doc["_id"]),
        filename=doc["filename"],
        original_filename=doc["original_filename"],
        file_format=doc["file_format"],
        file_size_bytes=doc.get("file_size_bytes", 0),
        total_rows=doc.get("total_rows", 0),
        total_columns=doc.get("total_columns", 0),
        columns=doc.get("columns", []),
        dtypes=doc.get("dtypes", {}),
        uploaded_at=doc.get("uploaded_at", datetime.now(timezone.utc)),
        analysis_status=doc.get("analysis_status", "pending"),
        cleaning_status=doc.get("cleaning_status", "not_cleaned"),
        quality_score=doc.get("quality_score"),
        issues_count=doc.get("issues_count", 0),
        has_cleaned_version=bool(doc.get("cleaned_file_path")),
    )


async def get_owned_dataset(
    dataset_id: str,
    user_id: str,
    db: AsyncIOMotorDatabase,
) -> Dict[str, Any]:
    ds_oid = parse_object_id(dataset_id, "dataset ID")
    user_oid = ObjectId(user_id)
    doc = await db.datasets.find_one({"_id": ds_oid, "user_id": user_oid})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")
    return doc


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    dest_path, stored_filename, file_format, size_bytes, df = await save_uploaded_dataset(
        file, current_user["id"]
    )

    columns = [str(c) for c in df.columns]
    dtypes = {str(k): str(v) for k, v in df.dtypes.items()}
    now = datetime.now(timezone.utc)

    doc = {
        "user_id": ObjectId(current_user["id"]),
        "filename": stored_filename,
        "original_filename": file.filename or stored_filename,
        "file_format": file_format,
        "file_path": str(dest_path),
        "cleaned_file_path": None,
        "file_size_bytes": size_bytes,
        "total_rows": int(df.shape[0]),
        "total_columns": int(df.shape[1]),
        "columns": columns,
        "dtypes": dtypes,
        "uploaded_at": now,
        "analysis_status": "pending",
        "cleaning_status": "not_cleaned",
        "quality_score": None,
        "issues_count": 0,
    }
    res = await db.datasets.insert_one(doc)
    doc["_id"] = res.inserted_id

    await log_audit(
        db,
        current_user["id"],
        "UPLOAD",
        dataset_id=str(res.inserted_id),
        dataset_name=doc["original_filename"],
        details={"rows": doc["total_rows"], "columns": doc["total_columns"], "format": file_format, "size_bytes": size_bytes},
    )

    preview = sanitize_for_json(df.head(25).to_dict(orient="records"))
    return {
        "dataset": _serialize_dataset(doc).model_dump(),
        "preview": preview,
    }


@router.get("/", response_model=List[DatasetSummaryItem])
async def list_datasets(
    q: Optional[str] = Query(None, description="Search by filename"),
    file_format: Optional[str] = Query(None, alias="format"),
    analysis_status: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    query: Dict[str, Any] = {"user_id": ObjectId(current_user["id"])}
    if q:
        query["original_filename"] = {"$regex": q.strip(), "$options": "i"}
    if file_format:
        query["file_format"] = file_format.lower().strip()
    if analysis_status:
        query["analysis_status"] = analysis_status.lower().strip()

    cursor = db.datasets.find(query).sort("uploaded_at", -1)
    docs = await cursor.to_list(length=200)
    return [_serialize_dataset(d) for d in docs]


@router.get("/{dataset_id}", response_model=DatasetSummaryItem)
async def get_dataset_details(
    dataset_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    doc = await get_owned_dataset(dataset_id, current_user["id"], db)
    return _serialize_dataset(doc)


@router.get("/{dataset_id}/preview")
async def preview_dataset(
    dataset_id: str,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    source: str = Query("original", pattern="^(original|cleaned)$"),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    doc = await get_owned_dataset(dataset_id, current_user["id"], db)
    if source == "cleaned" and doc.get("cleaned_file_path"):
        target_path = Path(doc["cleaned_file_path"])
        fmt = "csv"
    else:
        target_path = Path(doc["file_path"])
        fmt = doc["file_format"]

    df = load_dataframe(target_path, fmt)
    slice_df = df.iloc[offset : offset + limit]
    return sanitize_for_json({
        "dataset_id": dataset_id,
        "source": "cleaned" if (source == "cleaned" and doc.get("cleaned_file_path")) else "original",
        "total_rows": int(df.shape[0]),
        "total_columns": int(df.shape[1]),
        "columns": [str(c) for c in df.columns],
        "dtypes": {str(k): str(v) for k, v in df.dtypes.items()},
        "offset": offset,
        "limit": limit,
        "rows": slice_df.to_dict(orient="records"),
    })


@router.get("/{dataset_id}/download")
async def download_dataset(
    dataset_id: str,
    version: str = Query("original", pattern="^(original|cleaned)$"),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    settings = get_settings()
    doc = await get_owned_dataset(dataset_id, current_user["id"], db)
    if version == "cleaned" and doc.get("cleaned_file_path"):
        path = ensure_safe_path(settings.CLEANED_DIR, Path(doc["cleaned_file_path"]))
        dl_name = f"cleaned_{Path(doc['original_filename']).stem}.csv"
    else:
        path = ensure_safe_path(settings.UPLOAD_DIR, Path(doc["file_path"]))
        dl_name = doc["original_filename"]

    if not path.exists():
        raise HTTPException(status_code=404, detail="Dataset file not found.")

    return FileResponse(path=str(path), filename=dl_name, media_type="application/octet-stream")


@router.delete("/{dataset_id}")
async def delete_dataset(
    dataset_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    settings = get_settings()
    doc = await get_owned_dataset(dataset_id, current_user["id"], db)

    remove_file_safely(settings.UPLOAD_DIR, doc.get("file_path"))
    remove_file_safely(settings.CLEANED_DIR, doc.get("cleaned_file_path"))

    ds_oid = ObjectId(dataset_id)
    user_oid = ObjectId(current_user["id"])
    await db.analysis_reports.delete_many({"dataset_id": ds_oid, "user_id": user_oid})
    await db.cleaning_jobs.delete_many({"dataset_id": ds_oid, "user_id": user_oid})
    await db.datasets.delete_one({"_id": ds_oid, "user_id": user_oid})

    await log_audit(
        db,
        current_user["id"],
        "DELETE",
        dataset_id=dataset_id,
        dataset_name=doc.get("original_filename"),
        details={"message": "Dataset and associated analysis/cleaning artifacts deleted."},
    )
    return {"message": "Dataset deleted successfully."}
