from collections import Counter, defaultdict
from typing import Any, Dict, List
from bson import ObjectId
from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from ..database import get_db
from ..utils.security import get_current_user
from ..utils.validators import sanitize_for_json

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats")
async def get_dashboard_stats(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    user_oid = ObjectId(current_user["id"])

    datasets = await db.datasets.find({"user_id": user_oid}).sort("uploaded_at", -1).to_list(length=500)
    analyses = await db.analysis_reports.find({"user_id": user_oid}).sort("created_at", -1).to_list(length=500)
    cleaning_jobs = await db.cleaning_jobs.find({"user_id": user_oid}).sort("created_at", -1).to_list(length=500)
    audits = await db.audit_reports.find({"user_id": user_oid}).sort("timestamp", -1).to_list(length=20)

    total_datasets = len(datasets)
    total_analyzed = len({str(a["dataset_id"]) for a in analyses})
    total_cleaned = len({str(c["dataset_id"]) for c in cleaning_jobs})

    # Latest analysis per dataset for accurate issue & quality metrics
    latest_by_ds: Dict[str, Dict[str, Any]] = {}
    for a in analyses:
        ds_key = str(a["dataset_id"])
        if ds_key not in latest_by_ds:
            latest_by_ds[ds_key] = a

    quality_scores = [
        float(a["quality_score"]) for a in latest_by_ds.values() if a.get("quality_score") is not None
    ]
    avg_quality_score = round(sum(quality_scores) / len(quality_scores), 1) if quality_scores else 0.0

    total_detected_issues = sum(
        int(a.get("quality_report", {}).get("total_issues", 0)) for a in latest_by_ds.values()
    )

    # Chart 1: Dataset upload activity by day
    upload_by_day: Dict[str, int] = defaultdict(int)
    for d in datasets:
        day = d["uploaded_at"].strftime("%Y-%m-%d")
        upload_by_day[day] += 1
    upload_activity = [{"date": k, "uploads": upload_by_day[k]} for k in sorted(upload_by_day.keys())[-14:]]

    # Chart 2: Data quality trends across recent analyses
    quality_trends = [
        {
            "label": a.get("dataset_name", "Dataset")[:18],
            "date": a["created_at"].strftime("%m-%d %H:%M"),
            "quality_score": a.get("quality_score", 0),
        }
        for a in reversed(analyses[:12])
    ]

    # Chart 3: Missing values distribution across analyzed datasets
    missing_distribution = [
        {
            "dataset": a.get("dataset_name", "Dataset")[:18],
            "missing_pct": a.get("dataset_summary", {}).get("missing_percentage", 0),
            "missing_count": a.get("dataset_summary", {}).get("total_missing_values", 0),
        }
        for a in list(latest_by_ds.values())[:10]
    ]

    # Chart 4: Issue categories breakdown
    cat_counter: Counter = Counter()
    for a in latest_by_ds.values():
        for issue in a.get("quality_report", {}).get("issues", []):
            cat_counter[issue.get("category", "Other")] += 1
    issue_categories = [{"category": k, "count": v} for k, v in cat_counter.items()]

    # Chart 5: Cleaning activity by day
    clean_by_day: Dict[str, int] = defaultdict(int)
    for c in cleaning_jobs:
        day = c["created_at"].strftime("%Y-%m-%d")
        clean_by_day[day] += 1
    cleaning_activity = [{"date": k, "cleanings": clean_by_day[k]} for k in sorted(clean_by_day.keys())[-14:]]

    recent_uploads = [
        {
            "id": str(d["_id"]),
            "name": d["original_filename"],
            "format": d["file_format"],
            "rows": d.get("total_rows", 0),
            "columns": d.get("total_columns", 0),
            "quality_score": d.get("quality_score"),
            "uploaded_at": d["uploaded_at"].isoformat(),
        }
        for d in datasets[:5]
    ]

    recent_analyses = [
        {
            "id": str(a["_id"]),
            "dataset_id": str(a["dataset_id"]),
            "dataset_name": a.get("dataset_name", "Dataset"),
            "quality_score": a.get("quality_score"),
            "health_status": a.get("health_status"),
            "issues_count": a.get("quality_report", {}).get("total_issues", 0),
            "created_at": a["created_at"].isoformat(),
        }
        for a in analyses[:5]
    ]

    recent_cleanings = [
        {
            "id": str(c["_id"]),
            "dataset_id": str(c["dataset_id"]),
            "dataset_name": c.get("dataset_name", "Dataset"),
            "changes_count": len(c.get("changes_log", [])),
            "before_rows": c.get("before", {}).get("rows", 0),
            "after_rows": c.get("after", {}).get("rows", 0),
            "post_cleaning_quality_score": c.get("post_cleaning_quality_score"),
            "created_at": c["created_at"].isoformat(),
        }
        for c in cleaning_jobs[:5]
    ]

    recent_activities = [
        {
            "id": str(item["_id"]),
            "action": item["action"],
            "dataset_name": item.get("dataset_name"),
            "details": item.get("details", {}),
            "timestamp": item["timestamp"].isoformat(),
        }
        for item in audits[:10]
    ]

    return sanitize_for_json({
        "kpis": {
            "total_datasets": total_datasets,
            "total_analyzed": total_analyzed,
            "total_cleaned": total_cleaned,
            "total_detected_issues": total_detected_issues,
            "avg_quality_score": avg_quality_score,
        },
        "charts": {
            "upload_activity": upload_activity,
            "quality_trends": quality_trends,
            "missing_distribution": missing_distribution,
            "issue_categories": issue_categories,
            "cleaning_activity": cleaning_activity,
        },
        "recent_uploads": recent_uploads,
        "recent_analyses": recent_analyses,
        "recent_cleanings": recent_cleanings,
        "recent_activities": recent_activities,
    })
