from pathlib import Path
from typing import Any, Dict
from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from ..database import get_db
from ..models.audit import log_audit
from ..models.dataset import DriftCompareRequest
from ..services.drift_service import compare_datasets
from ..utils.file_handler import load_dataframe
from ..utils.security import get_current_user
from .datasets import get_owned_dataset

router = APIRouter(prefix="/api/drift", tags=["Drift Detection"])


@router.post("/compare")
async def compare_train_test_drift(
    payload: DriftCompareRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    if payload.train_dataset_id == payload.test_dataset_id:
        raise HTTPException(
            status_code=400,
            detail="Please select two different datasets (Training and Test/Production) for drift comparison.",
        )

    train_doc = await get_owned_dataset(payload.train_dataset_id, current_user["id"], db)
    test_doc = await get_owned_dataset(payload.test_dataset_id, current_user["id"], db)

    train_df = load_dataframe(Path(train_doc["file_path"]), train_doc["file_format"])
    test_df = load_dataframe(Path(test_doc["file_path"]), test_doc["file_format"])

    report = compare_datasets(train_df, test_df, threshold=payload.threshold)

    await log_audit(
        db,
        current_user["id"],
        "DRIFT_COMPARE",
        dataset_id=payload.train_dataset_id,
        dataset_name=f"{train_doc['original_filename']} vs {test_doc['original_filename']}",
        details={
            "drift_score": report["drift_score"],
            "overall_severity": report["overall_severity"],
            "affected_features_count": report["affected_features_count"],
        },
    )

    return {
        "train_dataset": {"id": payload.train_dataset_id, "name": train_doc["original_filename"]},
        "test_dataset": {"id": payload.test_dataset_id, "name": test_doc["original_filename"]},
        **report,
    }
