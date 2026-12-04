"""Login & Activity Monitoring Helpers for DataDoctor AI."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
from bson import ObjectId
from fastapi import Request
from motor.motor_asyncio import AsyncIOMotorDatabase


def parse_user_agent(user_agent: Optional[str]) -> Tuple[str, str]:
    ua = (user_agent or "").lower()
    if not ua:
        return "Unknown", "Unknown"

    if "edg/" in ua or "edge/" in ua:
        browser = "Microsoft Edge"
    elif "opr/" in ua or "opera" in ua:
        browser = "Opera"
    elif "chrome/" in ua and "chromium" not in ua:
        browser = "Google Chrome"
    elif "firefox/" in ua:
        browser = "Mozilla Firefox"
    elif "safari/" in ua and "chrome/" not in ua:
        browser = "Apple Safari"
    elif "python" in ua or "httpx" in ua or "curl" in ua or "postman" in ua:
        browser = "API Client"
    else:
        browser = "Other Browser"

    if "mobile" in ua or "android" in ua or "iphone" in ua:
        device = "Mobile"
    elif "ipad" in ua or "tablet" in ua:
        device = "Tablet"
    elif "windows" in ua:
        device = "Windows Desktop"
    elif "macintosh" in ua or "mac os" in ua:
        device = "macOS Desktop"
    elif "linux" in ua:
        device = "Linux Desktop"
    elif browser == "API Client":
        device = "Automated / API"
    else:
        device = "Desktop"

    return browser, device


def sanitize_ip(request: Optional[Request]) -> str:
    if request is None or request.client is None or not request.client.host:
        return "unknown"
    host = request.client.host.strip()
    if host in ("127.0.0.1", "::1", "testclient"):
        return host
    # Privacy-preserving IPv4 truncation (/24) for retention compliance
    parts = host.split(".")
    if len(parts) == 4:
        return f"{parts[0]}.{parts[1]}.{parts[2]}.0"
    return host[:32]


async def record_login_event(
    db: AsyncIOMotorDatabase,
    request: Optional[Request],
    email: str,
    user_id: Optional[str],
    status: str,
    event_type: str = "user_login",
    reason: Optional[str] = None,
) -> str:
    now = datetime.now(timezone.utc)
    normalized_email = email.lower().strip()
    final_status = status

    if status == "failed":
        window_start = now - timedelta(minutes=15)
        recent_cursor = db.login_logs.find({
            "email": normalized_email,
            "timestamp": {"$gte": window_start},
        })
        recent = await recent_cursor.to_list(length=20)
        recent_failures = sum(1 for r in recent if r.get("status") in ("failed", "suspicious"))
        if recent_failures >= 2:
            final_status = "suspicious"

    ua_str = request.headers.get("user-agent", "") if request else ""
    browser, device = parse_user_agent(ua_str)
    ip_address = sanitize_ip(request)

    await db.login_logs.insert_one({
        "user_id": ObjectId(user_id) if user_id and ObjectId.is_valid(user_id) else user_id,
        "email": normalized_email,
        "status": final_status,
        "event_type": event_type,
        "ip_address": ip_address,
        "browser": browser,
        "device": device,
        "reason": reason,
        "timestamp": now,
    })
    return final_status


async def record_activity(
    db: AsyncIOMotorDatabase,
    user_id: str,
    action: str,
    description: str,
    dataset_id: Optional[str] = None,
    dataset_name: Optional[str] = None,
    status: str = "success",
    user_name: Optional[str] = None,
) -> None:
    resolved_name = user_name
    user_oid = ObjectId(user_id) if ObjectId.is_valid(user_id) else user_id
    if not resolved_name and ObjectId.is_valid(user_id):
        user_doc = await db.users.find_one({"_id": user_oid})
        if user_doc:
            resolved_name = user_doc.get("name")

    await db.activity_logs.insert_one({
        "user_id": user_oid,
        "user_name": resolved_name or "Unknown User",
        "action": action,
        "description": description,
        "dataset_id": ObjectId(dataset_id) if dataset_id and ObjectId.is_valid(dataset_id) else dataset_id,
        "dataset_name": dataset_name,
        "status": status,
        "timestamp": datetime.now(timezone.utc),
    })
