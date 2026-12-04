from pathlib import Path
from typing import Any, Dict
from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from ..database import get_db
from ..models.audit import log_audit
from ..models.dataset import VisualizationRequest
from ..services.visualization_service import build_chart
from ..utils.file_handler import load_dataframe
from ..utils.security import get_current_user
from .datasets import get_owned_dataset

router = APIRouter(prefix="/api/visualization", tags=["Visualizations"])


@router.post("/{dataset_id}")
async def generate_visualization(
    dataset_id: str,
    payload: VisualizationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    doc = await get_owned_dataset(dataset_id, current_user["id"], db)
    if payload.source == "cleaned" and doc.get("cleaned_file_path"):
        df = load_dataframe(Path(doc["cleaned_file_path"]), "csv")
    else:
        df = load_dataframe(Path(doc["file_path"]), doc["file_format"])

    figure = build_chart(
        df=df,
        chart_type=payload.chart_type,
        x_col=payload.x_col,
        y_col=payload.y_col,
        group_by=payload.group_by,
        agg=payload.agg,
    )
    await log_audit(
        db,
        current_user["id"],
        "VISUALIZATION_GENERATE",
        dataset_id=dataset_id,
        dataset_name=doc["original_filename"],
        details={"chart_type": payload.chart_type},
    )
    return {
        "dataset_id": dataset_id,
        "chart_type": payload.chart_type,
        "figure": figure,
    }
