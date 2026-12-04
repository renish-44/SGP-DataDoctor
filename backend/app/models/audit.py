from datetime import datetime, timezone
from typing import Any, Dict, Optional
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel

from ..utils.monitoring import record_activity


class AuditEntry(BaseModel):
    id: str
    user_id: str
    dataset_id: Optional[str] = None
    dataset_name: Optional[str] = None
    action: str
    details: Dict[str, Any] = {}
    timestamp: datetime


_ACTION_DESCRIPTIONS = {
    "REGISTER": "Registered a new DataDoctor AI account",
    "LOGIN": "Signed in to DataDoctor AI",
    "ADMIN_LOGIN": "Signed in to DataDoctor Administration",
    "LOGOUT": "Signed out of session",
    "UPLOAD": "Uploaded a dataset",
    "ANALYZE": "Ran automated EDA & data quality inspection",
    "CLEAN": "Executed data cleaning operations",
    "VISUALIZATION_GENERATE": "Generated an interactive visualization",
    "AI_ASK": "Consulted AI DataDoctor Assistant (metadata-only)",
    "REPORT_GENERATE": "Generated downloadable analysis report",
    "DRIFT_COMPARE": "Ran train/test distribution drift comparison",
    "TIMESERIES_PROFILE": "Profiled time-series dataset",
    "DELETE": "Deleted dataset and associated artifacts",
    "RESET_PASSWORD": "Reset account password",
    "UPDATE_SETTINGS": "Updated profile or AI settings",
    "FORGOT_PASSWORD_EMAIL_SENT": "Requested password reset email",
}


async def log_audit(
    db: AsyncIOMotorDatabase,
    user_id: str,
    action: str,
    dataset_id: Optional[str] = None,
    dataset_name: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    status: str = "success",
) -> None:
    now = datetime.now(timezone.utc)
    await db.audit_reports.insert_one(
        {
            "user_id": ObjectId(user_id) if ObjectId.is_valid(user_id) else user_id,
            "dataset_id": ObjectId(dataset_id) if dataset_id and ObjectId.is_valid(dataset_id) else dataset_id,
            "dataset_name": dataset_name,
            "action": action,
            "details": details or {},
            "timestamp": now,
        }
    )

    desc = _ACTION_DESCRIPTIONS.get(action, f"Performed action {action}")
    if dataset_name and action not in ("REGISTER", "LOGIN", "ADMIN_LOGIN", "LOGOUT"):
        desc = f"{desc}: {dataset_name}"

    await record_activity(
        db=db,
        user_id=user_id,
        action=action,
        description=desc,
        dataset_id=dataset_id,
        dataset_name=dataset_name,
        status=status,
    )
