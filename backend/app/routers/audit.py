from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from ..database import get_db
from ..utils.security import get_current_user
from ..utils.validators import sanitize_for_json

router = APIRouter(prefix="/api/audit", tags=["Audit History"])


@router.get("/")
async def list_audit_history(
    action: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> List[Dict[str, Any]]:
    query: Dict[str, Any] = {"user_id": ObjectId(current_user["id"])}
    if action:
        query["action"] = action.upper().strip()

    cursor = db.audit_reports.find(query).sort("timestamp", -1).limit(limit)
    docs = await cursor.to_list(length=limit)
    return sanitize_for_json([
        {
            "id": str(d["_id"]),
            "user_id": str(d["user_id"]),
            "dataset_id": str(d["dataset_id"]) if d.get("dataset_id") else None,
            "dataset_name": d.get("dataset_name"),
            "action": d["action"],
            "details": d.get("details", {}),
            "timestamp": d["timestamp"].isoformat(),
        }
        for d in docs
    ])
