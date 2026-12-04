"""Admin Dashboard, User Management, Login/Activity Monitoring & System Analytics APIs."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel, Field

from ..config import get_settings
from ..database import get_db
from ..models.audit import log_audit
from ..models.user import AdminProfileUpdateRequest, AdminUserStatusRequest
from ..utils.file_handler import remove_file_safely
from ..utils.security import hash_password, parse_object_id, require_admin, verify_password
from ..utils.validators import sanitize_for_json

router = APIRouter(prefix="/api/admin", tags=["Admin Panel"])


class SystemSettingsUpdateRequest(BaseModel):
    max_upload_size_mb: Optional[int] = Field(None, ge=1, le=500)
    login_log_retention_days: Optional[int] = Field(None, ge=7, le=365)
    enable_demo_user: Optional[bool] = None


def _parse_dt(val: Optional[str], end_of_day: bool = False) -> Optional[datetime]:
    if not val:
        return None
    try:
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        if end_of_day and len(val) <= 10:
            dt = dt + timedelta(days=1) - timedelta(seconds=1)
        return dt
    except Exception:
        return None


def _safe_user_summary(
    doc: Dict[str, Any],
    datasets_count: int = 0,
    analyses_count: int = 0,
    cleanings_count: int = 0,
) -> Dict[str, Any]:
    return {
        "id": str(doc["_id"]),
        "name": doc.get("name", ""),
        "email": doc.get("email", ""),
        "role": doc.get("role", "user"),
        "account_status": doc.get("account_status", "active"),
        "created_at": doc["created_at"].isoformat() if doc.get("created_at") else None,
        "last_login": doc["last_login"].isoformat() if doc.get("last_login") else None,
        "datasets_count": datasets_count,
        "analyses_count": analyses_count,
        "cleanings_count": cleanings_count,
    }


def _in_range(dt: Optional[datetime], start: datetime, end: datetime) -> bool:
    if dt is None:
        return False
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return start <= dt <= end


@router.get("/dashboard/stats")
async def admin_dashboard_stats(
    admin_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    users = await db.users.find({}).sort("created_at", -1).to_list(length=5000)
    datasets = await db.datasets.find({}).sort("uploaded_at", -1).to_list(length=5000)
    analyses = await db.analysis_reports.find({}).sort("created_at", -1).to_list(length=5000)
    cleanings = await db.cleaning_jobs.find({}).sort("created_at", -1).to_list(length=5000)
    reports = await db.reports.find({}).sort("created_at", -1).to_list(length=5000)
    login_logs = await db.login_logs.find({}).sort("timestamp", -1).to_list(length=5000)
    activity_logs = await db.activity_logs.find({}).sort("timestamp", -1).to_list(length=20)

    total_users = len(users)
    active_users = sum(1 for u in users if u.get("account_status", "active") == "active")
    inactive_users = total_users - active_users

    total_datasets = len(datasets)
    total_analyzed = len({str(a["dataset_id"]) for a in analyses})
    total_cleaning_ops = len(cleanings)
    total_reports = len(reports)

    total_login_attempts = len(login_logs)
    successful_logins = sum(1 for l in login_logs if l.get("status") == "success")
    failed_logins = sum(1 for l in login_logs if l.get("status") in ("failed", "suspicious"))
    suspicious_logins = sum(1 for l in login_logs if l.get("status") == "suspicious")

    return sanitize_for_json({
        "kpis": {
            "total_registered_users": total_users,
            "active_users": active_users,
            "inactive_users": inactive_users,
            "total_datasets_uploaded": total_datasets,
            "total_datasets_analyzed": total_analyzed,
            "total_cleaning_operations": total_cleaning_ops,
            "total_login_attempts": total_login_attempts,
            "successful_logins": successful_logins,
            "failed_login_attempts": failed_logins,
            "suspicious_login_attempts": suspicious_logins,
            "total_reports_generated": total_reports,
        },
        "recent_users": [_safe_user_summary(u) for u in users[:5]],
        "recent_logins": [
            {
                "id": str(l["_id"]),
                "email": l.get("email"),
                "status": l.get("status"),
                "event_type": l.get("event_type"),
                "browser": l.get("browser"),
                "device": l.get("device"),
                "timestamp": l["timestamp"].isoformat(),
            }
            for l in login_logs[:8]
        ],
        "recent_activities": [
            {
                "id": str(a["_id"]),
                "user_name": a.get("user_name"),
                "action": a.get("action"),
                "description": a.get("description"),
                "dataset_name": a.get("dataset_name"),
                "status": a.get("status", "success"),
                "timestamp": a["timestamp"].isoformat(),
            }
            for a in activity_logs[:10]
        ],
    })


@router.get("/users")
async def list_users(
    q: Optional[str] = Query(None),
    account_status: Optional[str] = Query(None, alias="status"),
    role: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    sort_by: str = Query("created_at"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$"),
    page: int = Query(1, ge=1),
    limit: int = Query(15, ge=1, le=100),
    admin_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    all_users = await db.users.find({}).to_list(length=5000)
    all_datasets = await db.datasets.find({}).to_list(length=5000)
    all_analyses = await db.analysis_reports.find({}).to_list(length=5000)
    all_cleanings = await db.cleaning_jobs.find({}).to_list(length=5000)

    ds_counts = Counter(str(d["user_id"]) for d in all_datasets)
    an_counts = Counter(str(a["user_id"]) for a in all_analyses)
    cl_counts = Counter(str(c["user_id"]) for c in all_cleanings)

    dt_from = _parse_dt(date_from)
    dt_to = _parse_dt(date_to, end_of_day=True)
    needle = q.lower().strip() if q else ""

    filtered: List[Dict[str, Any]] = []
    for u in all_users:
        if needle and needle not in u.get("name", "").lower() and needle not in u.get("email", "").lower():
            continue
        if account_status and u.get("account_status", "active") != account_status:
            continue
        if role and u.get("role", "user") != role:
            continue
        created_at = u.get("created_at")
        if dt_from and created_at:
            c_utc = created_at if created_at.tzinfo else created_at.replace(tzinfo=timezone.utc)
            if c_utc < dt_from:
                continue
        if dt_to and created_at:
            c_utc = created_at if created_at.tzinfo else created_at.replace(tzinfo=timezone.utc)
            if c_utc > dt_to:
                continue

        uid = str(u["_id"])
        filtered.append(
            _safe_user_summary(
                u,
                datasets_count=ds_counts[uid],
                analyses_count=an_counts[uid],
                cleanings_count=cl_counts[uid],
            )
        )

    valid_sort = {"created_at", "name", "email", "last_login", "account_status", "datasets_count"}
    sort_key = sort_by if sort_by in valid_sort else "created_at"
    reverse = sort_order == "desc"
    filtered.sort(key=lambda item: (item.get(sort_key) is None, str(item.get(sort_key) or "")), reverse=reverse)

    total = len(filtered)
    start_idx = (page - 1) * limit
    items = filtered[start_idx : start_idx + limit]

    return sanitize_for_json({
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": max(1, (total + limit - 1) // limit),
    })


@router.get("/users/{user_id}")
async def get_user_detail(
    user_id: str,
    admin_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    u_oid = parse_object_id(user_id, "user ID")
    user_doc = await db.users.find_one({"_id": u_oid})
    if not user_doc:
        raise HTTPException(status_code=404, detail="User not found.")

    datasets = await db.datasets.find({"user_id": u_oid}).sort("uploaded_at", -1).to_list(length=500)
    analyses = await db.analysis_reports.find({"user_id": u_oid}).to_list(length=500)
    cleanings = await db.cleaning_jobs.find({"user_id": u_oid}).to_list(length=500)
    reports = await db.reports.find({"user_id": u_oid}).to_list(length=500)
    activities = await db.activity_logs.find({"user_id": u_oid}).sort("timestamp", -1).limit(40).to_list(length=40)
    logins = await db.login_logs.find({"email": user_doc["email"]}).sort("timestamp", -1).limit(20).to_list(length=20)

    return sanitize_for_json({
        "user": {
            **_safe_user_summary(
                user_doc,
                datasets_count=len(datasets),
                analyses_count=len(analyses),
                cleanings_count=len(cleanings),
            ),
            "reports_count": len(reports),
        },
        "datasets": [
            {
                "id": str(d["_id"]),
                "original_filename": d.get("original_filename"),
                "file_format": d.get("file_format"),
                "total_rows": d.get("total_rows", 0),
                "total_columns": d.get("total_columns", 0),
                "analysis_status": d.get("analysis_status", "pending"),
                "quality_score": d.get("quality_score"),
                "uploaded_at": d["uploaded_at"].isoformat(),
            }
            for d in datasets[:20]
        ],
        "activities": [
            {
                "id": str(a["_id"]),
                "action": a.get("action"),
                "description": a.get("description"),
                "dataset_name": a.get("dataset_name"),
                "status": a.get("status", "success"),
                "timestamp": a["timestamp"].isoformat(),
            }
            for a in activities
        ],
        "login_logs": [
            {
                "id": str(l["_id"]),
                "status": l.get("status"),
                "event_type": l.get("event_type"),
                "browser": l.get("browser"),
                "device": l.get("device"),
                "ip_address": l.get("ip_address"),
                "timestamp": l["timestamp"].isoformat(),
            }
            for l in logins
        ],
    })


@router.patch("/users/{user_id}/status")
async def update_user_status(
    user_id: str,
    payload: AdminUserStatusRequest,
    admin_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    u_oid = parse_object_id(user_id, "user ID")
    if str(u_oid) == admin_user["id"]:
        raise HTTPException(status_code=400, detail="Administrators cannot deactivate their own account.")

    target = await db.users.find_one({"_id": u_oid})
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.get("role") == "admin":
        raise HTTPException(status_code=403, detail="Cannot change account status of another administrator.")

    await db.users.update_one({"_id": u_oid}, {"$set": {"account_status": payload.account_status}})

    action = "ADMIN_ACTIVATE_USER" if payload.account_status == "active" else "ADMIN_DEACTIVATE_USER"
    await log_audit(
        db,
        admin_user["id"],
        action,
        details={"target_user_id": user_id, "target_email": target.get("email"), "status": payload.account_status},
    )

    updated = await db.users.find_one({"_id": u_oid})
    return {"message": f"User account {payload.account_status}.", "user": _safe_user_summary(updated)}


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    admin_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    settings = get_settings()
    u_oid = parse_object_id(user_id, "user ID")
    if str(u_oid) == admin_user["id"]:
        raise HTTPException(status_code=400, detail="Administrators cannot delete their own account.")

    target = await db.users.find_one({"_id": u_oid})
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.get("role") == "admin":
        raise HTTPException(status_code=403, detail="Cannot delete an administrator account.")

    user_datasets = await db.datasets.find({"user_id": u_oid}).to_list(length=1000)
    for ds in user_datasets:
        remove_file_safely(settings.UPLOAD_DIR, ds.get("file_path"))
        remove_file_safely(settings.CLEANED_DIR, ds.get("cleaned_file_path"))

    user_reports = await db.reports.find({"user_id": u_oid}).to_list(length=1000)
    for rep in user_reports:
        remove_file_safely(settings.REPORTS_DIR, rep.get("file_path"))

    await db.datasets.delete_many({"user_id": u_oid})
    await db.analysis_reports.delete_many({"user_id": u_oid})
    await db.cleaning_jobs.delete_many({"user_id": u_oid})
    await db.reports.delete_many({"user_id": u_oid})
    await db.password_resets.delete_many({"user_id": u_oid})
    await db.users.delete_one({"_id": u_oid})

    await log_audit(
        db,
        admin_user["id"],
        "ADMIN_DELETE_USER",
        details={"deleted_user_id": user_id, "deleted_email": target.get("email")},
    )
    return {"message": f"User '{target.get('email')}' and all associated datasets deleted."}


@router.get("/login-logs")
async def list_login_logs(
    login_status: Optional[str] = Query(None, alias="status"),
    email: Optional[str] = Query(None),
    event_type: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=200),
    admin_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    logs = await db.login_logs.find({}).sort("timestamp", -1).to_list(length=5000)
    dt_from = _parse_dt(date_from)
    dt_to = _parse_dt(date_to, end_of_day=True)
    email_needle = email.lower().strip() if email else ""

    filtered = []
    for l in logs:
        if login_status and l.get("status") != login_status:
            continue
        if email_needle and email_needle not in l.get("email", "").lower():
            continue
        if event_type and l.get("event_type") != event_type:
            continue
        ts = l.get("timestamp")
        if dt_from and ts:
            t_utc = ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)
            if t_utc < dt_from:
                continue
        if dt_to and ts:
            t_utc = ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)
            if t_utc > dt_to:
                continue
        filtered.append({
            "id": str(l["_id"]),
            "user_id": str(l["user_id"]) if l.get("user_id") else None,
            "email": l.get("email"),
            "status": l.get("status"),
            "event_type": l.get("event_type"),
            "ip_address": l.get("ip_address"),
            "browser": l.get("browser"),
            "device": l.get("device"),
            "reason": l.get("reason"),
            "timestamp": l["timestamp"].isoformat(),
        })

    total = len(filtered)
    start_idx = (page - 1) * limit
    return sanitize_for_json({
        "items": filtered[start_idx : start_idx + limit],
        "total": total,
        "page": page,
        "limit": limit,
        "pages": max(1, (total + limit - 1) // limit),
    })


@router.get("/login-logs/stats")
async def get_login_log_stats(
    admin_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    logs = await db.login_logs.find({}).sort("timestamp", -1).to_list(length=5000)

    total = len(logs)
    successful = sum(1 for l in logs if l.get("status") == "success")
    failed = sum(1 for l in logs if l.get("status") == "failed")
    suspicious = sum(1 for l in logs if l.get("status") == "suspicious")

    fail_by_email: Counter = Counter()
    for l in logs:
        if l.get("status") in ("failed", "suspicious"):
            fail_by_email[l.get("email", "unknown")] += 1

    suspicious_accounts = [
        {"email": em, "failed_attempts": cnt}
        for em, cnt in fail_by_email.most_common(10)
        if cnt >= 3
    ]

    by_day: Dict[str, Dict[str, int]] = defaultdict(lambda: {"success": 0, "failed": 0, "suspicious": 0})
    for l in logs:
        day = l["timestamp"].strftime("%Y-%m-%d")
        st = l.get("status", "failed")
        if st in by_day[day]:
            by_day[day][st] += 1

    daily_series = [
        {"date": day, **counts}
        for day, counts in sorted(by_day.items())[-14:]
    ]

    return sanitize_for_json({
        "total_attempts": total,
        "successful_attempts": successful,
        "failed_attempts": failed,
        "suspicious_attempts": suspicious,
        "suspicious_accounts": suspicious_accounts,
        "daily_series": daily_series,
    })


@router.get("/activity-logs")
async def list_activity_logs(
    user_id: Optional[str] = Query(None),
    action: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=200),
    admin_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    logs = await db.activity_logs.find({}).sort("timestamp", -1).to_list(length=5000)
    dt_from = _parse_dt(date_from)
    dt_to = _parse_dt(date_to, end_of_day=True)

    filtered = []
    for l in logs:
        if user_id and str(l.get("user_id")) != user_id:
            continue
        if action and l.get("action") != action.upper().strip():
            continue
        ts = l.get("timestamp")
        if dt_from and ts:
            t_utc = ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)
            if t_utc < dt_from:
                continue
        if dt_to and ts:
            t_utc = ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)
            if t_utc > dt_to:
                continue
        filtered.append({
            "id": str(l["_id"]),
            "user_id": str(l.get("user_id")) if l.get("user_id") else None,
            "user_name": l.get("user_name", "Unknown User"),
            "action": l.get("action"),
            "description": l.get("description"),
            "dataset_id": str(l["dataset_id"]) if l.get("dataset_id") else None,
            "dataset_name": l.get("dataset_name"),
            "status": l.get("status", "success"),
            "timestamp": l["timestamp"].isoformat(),
        })

    total = len(filtered)
    start_idx = (page - 1) * limit
    return sanitize_for_json({
        "items": filtered[start_idx : start_idx + limit],
        "total": total,
        "page": page,
        "limit": limit,
        "pages": max(1, (total + limit - 1) // limit),
    })


@router.get("/datasets")
async def list_all_datasets(
    q: Optional[str] = Query(None),
    file_format: Optional[str] = Query(None, alias="format"),
    analysis_status: Optional[str] = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    admin_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    datasets = await db.datasets.find({}).sort("uploaded_at", -1).to_list(length=5000)
    users = await db.users.find({}).to_list(length=5000)
    user_map = {str(u["_id"]): {"name": u.get("name", "Unknown"), "email": u.get("email", "")} for u in users}

    needle = q.lower().strip() if q else ""
    filtered = []
    for d in datasets:
        owner = user_map.get(str(d.get("user_id")), {"name": "Deleted User", "email": ""})
        if needle:
            if (
                needle not in d.get("original_filename", "").lower()
                and needle not in owner["name"].lower()
                and needle not in owner["email"].lower()
            ):
                continue
        if file_format and d.get("file_format") != file_format.lower().strip():
            continue
        if analysis_status and d.get("analysis_status") != analysis_status.lower().strip():
            continue

        filtered.append({
            "id": str(d["_id"]),
            "dataset_name": d.get("original_filename"),
            "uploaded_by_id": str(d.get("user_id")),
            "uploaded_by_name": owner["name"],
            "uploaded_by_email": owner["email"],
            "file_format": d.get("file_format"),
            "file_size_bytes": d.get("file_size_bytes", 0),
            "total_rows": d.get("total_rows", 0),
            "total_columns": d.get("total_columns", 0),
            "uploaded_at": d["uploaded_at"].isoformat(),
            "analysis_status": d.get("analysis_status", "pending"),
            "cleaning_status": d.get("cleaning_status", "not_cleaned"),
            "quality_score": d.get("quality_score"),
            "issues_count": d.get("issues_count", 0),
        })

    total = len(filtered)
    start_idx = (page - 1) * limit
    return sanitize_for_json({
        "items": filtered[start_idx : start_idx + limit],
        "total": total,
        "page": page,
        "limit": limit,
        "pages": max(1, (total + limit - 1) // limit),
    })


@router.delete("/datasets/{dataset_id}")
async def admin_delete_dataset(
    dataset_id: str,
    admin_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    settings = get_settings()
    ds_oid = parse_object_id(dataset_id, "dataset ID")
    doc = await db.datasets.find_one({"_id": ds_oid})
    if not doc:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    remove_file_safely(settings.UPLOAD_DIR, doc.get("file_path"))
    remove_file_safely(settings.CLEANED_DIR, doc.get("cleaned_file_path"))

    await db.analysis_reports.delete_many({"dataset_id": ds_oid})
    await db.cleaning_jobs.delete_many({"dataset_id": ds_oid})
    await db.datasets.delete_one({"_id": ds_oid})

    await log_audit(
        db,
        admin_user["id"],
        "ADMIN_DELETE_DATASET",
        dataset_id=dataset_id,
        dataset_name=doc.get("original_filename"),
        details={"owner_id": str(doc.get("user_id"))},
    )
    return {"message": f"Dataset '{doc.get('original_filename')}' deleted."}


@router.get("/analytics")
async def get_system_analytics(
    date_range: str = Query("30d", alias="range", pattern="^(today|7d|30d|90d|custom)$"),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    admin_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    if date_range == "today":
        start_dt = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end_dt = now
    elif date_range == "7d":
        start_dt = now - timedelta(days=7)
        end_dt = now
    elif date_range == "90d":
        start_dt = now - timedelta(days=90)
        end_dt = now
    elif date_range == "custom":
        start_dt = _parse_dt(start_date) or (now - timedelta(days=30))
        end_dt = _parse_dt(end_date, end_of_day=True) or now
    else:  # 30d
        start_dt = now - timedelta(days=30)
        end_dt = now

    users = await db.users.find({}).to_list(length=5000)
    login_logs = await db.login_logs.find({}).to_list(length=5000)
    datasets = await db.datasets.find({}).to_list(length=5000)
    analyses = await db.analysis_reports.find({}).to_list(length=5000)
    cleanings = await db.cleaning_jobs.find({}).to_list(length=5000)
    activities = await db.activity_logs.find({}).to_list(length=5000)

    reg_by_day: Counter = Counter()
    for u in users:
        if _in_range(u.get("created_at"), start_dt, end_dt):
            reg_by_day[u["created_at"].strftime("%Y-%m-%d")] += 1

    login_daily: Dict[str, Dict[str, int]] = defaultdict(lambda: {"success": 0, "failed": 0, "suspicious": 0, "total": 0})
    login_outcomes = Counter()
    for l in login_logs:
        if _in_range(l.get("timestamp"), start_dt, end_dt):
            day = l["timestamp"].strftime("%Y-%m-%d")
            st = l.get("status", "failed")
            login_daily[day]["total"] += 1
            if st in login_daily[day]:
                login_daily[day][st] += 1
            login_outcomes[st] += 1

    uploads_by_day: Counter = Counter()
    for d in datasets:
        if _in_range(d.get("uploaded_at"), start_dt, end_dt):
            uploads_by_day[d["uploaded_at"].strftime("%Y-%m-%d")] += 1

    analyses_by_day: Counter = Counter()
    for a in analyses:
        if _in_range(a.get("created_at"), start_dt, end_dt):
            analyses_by_day[a["created_at"].strftime("%Y-%m-%d")] += 1

    cleanings_by_day: Counter = Counter()
    for c in cleanings:
        if _in_range(c.get("created_at"), start_dt, end_dt):
            cleanings_by_day[c["created_at"].strftime("%Y-%m-%d")] += 1

    act_dist: Counter = Counter()
    usage_by_day: Counter = Counter()
    for act in activities:
        if _in_range(act.get("timestamp"), start_dt, end_dt):
            act_dist[act.get("action", "OTHER")] += 1
            usage_by_day[act["timestamp"].strftime("%Y-%m-%d")] += 1

    all_days = sorted(
        set(reg_by_day) | set(login_daily) | set(uploads_by_day) | set(analyses_by_day) | set(cleanings_by_day) | set(usage_by_day)
    )

    return sanitize_for_json({
        "range": date_range,
        "start_date": start_dt.isoformat(),
        "end_date": end_dt.isoformat(),
        "user_registration_trends": [{"date": d, "registrations": reg_by_day[d]} for d in all_days],
        "daily_login_activity": [{"date": d, **login_daily[d]} for d in all_days],
        "login_outcome_breakdown": [
            {"status": "Successful", "count": login_outcomes["success"]},
            {"status": "Failed", "count": login_outcomes["failed"]},
            {"status": "Suspicious", "count": login_outcomes["suspicious"]},
        ],
        "dataset_upload_trends": [{"date": d, "uploads": uploads_by_day[d]} for d in all_days],
        "analysis_activity": [{"date": d, "analyses": analyses_by_day[d]} for d in all_days],
        "cleaning_activity": [{"date": d, "cleanings": cleanings_by_day[d]} for d in all_days],
        "user_activity_distribution": [{"action": k, "count": v} for k, v in act_dist.most_common()],
        "application_usage_trends": [{"date": d, "events": usage_by_day[d]} for d in all_days],
    })


@router.get("/profile")
async def get_admin_profile(admin_user: Dict[str, Any] = Depends(require_admin)):
    return sanitize_for_json({
        "id": admin_user["id"],
        "name": admin_user.get("name"),
        "email": admin_user.get("email"),
        "role": admin_user.get("role"),
        "account_status": admin_user.get("account_status", "active"),
        "must_change_password": bool(admin_user.get("must_change_password", False)),
        "last_login": admin_user["last_login"].isoformat() if admin_user.get("last_login") else None,
        "created_at": admin_user["created_at"].isoformat() if admin_user.get("created_at") else None,
    })


@router.patch("/profile")
async def update_admin_profile(
    payload: AdminProfileUpdateRequest,
    admin_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    updates: Dict[str, Any] = {}
    if payload.name is not None:
        updates["name"] = payload.name.strip()

    if payload.new_password is not None:
        if not verify_password(payload.current_password or "", admin_user.get("password_hash", "")):
            raise HTTPException(status_code=400, detail="Current password is incorrect.")
        updates["password_hash"] = hash_password(payload.new_password)
        updates["must_change_password"] = False

    if updates:
        await db.users.update_one({"_id": ObjectId(admin_user["id"])}, {"$set": updates})
        await log_audit(
            db,
            admin_user["id"],
            "ADMIN_UPDATE_PROFILE",
            details={"updated_fields": [k for k in updates.keys() if k != "password_hash"]},
        )

    updated = await db.users.find_one({"_id": ObjectId(admin_user["id"])})
    return sanitize_for_json({
        "message": "Administrator profile updated.",
        "profile": {
            "id": str(updated["_id"]),
            "name": updated.get("name"),
            "email": updated.get("email"),
            "role": updated.get("role"),
            "must_change_password": bool(updated.get("must_change_password", False)),
        },
    })


@router.get("/settings")
async def get_system_settings(admin_user: Dict[str, Any] = Depends(require_admin)):
    settings = get_settings()
    return {
        "app_name": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "max_upload_size_mb": settings.MAX_UPLOAD_SIZE_MB,
        "login_log_retention_days": settings.LOGIN_LOG_RETENTION_DAYS,
        "enable_demo_user": settings.ENABLE_DEMO_USER,
        "smtp_configured": settings.smtp_configured,
    }


@router.patch("/settings")
async def update_system_settings(
    payload: SystemSettingsUpdateRequest,
    admin_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    settings = get_settings()
    changed: Dict[str, Any] = {}
    if payload.max_upload_size_mb is not None:
        settings.MAX_UPLOAD_SIZE_MB = payload.max_upload_size_mb
        changed["max_upload_size_mb"] = payload.max_upload_size_mb
    if payload.login_log_retention_days is not None:
        settings.LOGIN_LOG_RETENTION_DAYS = payload.login_log_retention_days
        changed["login_log_retention_days"] = payload.login_log_retention_days
    if payload.enable_demo_user is not None:
        settings.ENABLE_DEMO_USER = payload.enable_demo_user
        changed["enable_demo_user"] = payload.enable_demo_user

    if changed:
        await log_audit(db, admin_user["id"], "ADMIN_UPDATE_SETTINGS", details=changed)

    return {
        "message": "System settings updated.",
        "settings": {
            "app_name": settings.APP_NAME,
            "environment": settings.ENVIRONMENT,
            "max_upload_size_mb": settings.MAX_UPLOAD_SIZE_MB,
            "login_log_retention_days": settings.LOGIN_LOG_RETENTION_DAYS,
            "enable_demo_user": settings.ENABLE_DEMO_USER,
            "smtp_configured": settings.smtp_configured,
        },
    }
