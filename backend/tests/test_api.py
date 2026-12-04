"""Comprehensive end-to-end test suite for DataDoctor AI FastAPI backend."""
from __future__ import annotations

import io
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
for p in (str(PROJECT_ROOT), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import app.main as main_mod
from app.config import get_settings
from app.database import get_db
from app.main import app


# ── Lightweight In-Memory Async MongoDB Double for Isolated Tests ────────────
class _InsertResult:
    def __init__(self, inserted_id: ObjectId):
        self.inserted_id = inserted_id


class _DeleteResult:
    def __init__(self, deleted_count: int):
        self.deleted_count = deleted_count


class _InMemoryCursor:
    def __init__(self, docs: List[Dict[str, Any]]):
        self._docs = list(docs)

    def sort(self, field: str, direction: int = 1):
        reverse = direction == -1
        self._docs.sort(key=lambda d: d.get(field) or "", reverse=reverse)
        return self

    def limit(self, n: int):
        self._docs = self._docs[:n]
        return self

    async def to_list(self, length: int = 100) -> List[Dict[str, Any]]:
        return [dict(d) for d in self._docs[:length]]


def _match_query(doc: Dict[str, Any], query: Dict[str, Any]) -> bool:
    for k, v in query.items():
        if k == "$or":
            if not any(_match_query(doc, sub_q) for sub_q in v):
                return False
            continue
        val = doc.get(k)
        if isinstance(v, dict):
            if "$regex" in v:
                pattern = v["$regex"]
                flags = re.IGNORECASE if "i" in v.get("$options", "") else 0
                if not re.search(pattern, str(val or ""), flags):
                    return False
            if "$gte" in v:
                if val is None or val < v["$gte"]:
                    return False
        else:
            if val != v:
                return False
    return True


class _InMemoryCollection:
    def __init__(self):
        self.docs: List[Dict[str, Any]] = []

    async def create_index(self, *args, **kwargs):
        return "idx"

    async def find_one(self, query: Dict[str, Any], sort: Optional[List[tuple]] = None) -> Optional[Dict[str, Any]]:
        matches = [d for d in self.docs if _match_query(d, query)]
        if sort:
            for field, direction in reversed(sort):
                matches.sort(key=lambda d: d.get(field) or "", reverse=(direction == -1))
        return dict(matches[0]) if matches else None

    async def insert_one(self, doc: Dict[str, Any]) -> _InsertResult:
        stored = dict(doc)
        if "_id" not in stored:
            stored["_id"] = ObjectId()
        self.docs.append(stored)
        return _InsertResult(stored["_id"])

    async def update_one(self, query: Dict[str, Any], update: Dict[str, Any]):
        for d in self.docs:
            if _match_query(d, query):
                if "$set" in update:
                    d.update(update["$set"])
                return

    async def delete_one(self, query: Dict[str, Any]) -> _DeleteResult:
        for i, d in enumerate(self.docs):
            if _match_query(d, query):
                self.docs.pop(i)
                return _DeleteResult(1)
        return _DeleteResult(0)

    async def delete_many(self, query: Dict[str, Any]) -> _DeleteResult:
        before = len(self.docs)
        self.docs = [d for d in self.docs if not _match_query(d, query)]
        return _DeleteResult(before - len(self.docs))

    def find(self, query: Optional[Dict[str, Any]] = None) -> _InMemoryCursor:
        q = query or {}
        matches = [dict(d) for d in self.docs if _match_query(d, q)]
        return _InMemoryCursor(matches)


class _InMemoryDatabase:
    def __init__(self):
        self.users = _InMemoryCollection()
        self.datasets = _InMemoryCollection()
        self.analysis_reports = _InMemoryCollection()
        self.cleaning_jobs = _InMemoryCollection()
        self.audit_reports = _InMemoryCollection()
        self.reports = _InMemoryCollection()
        self.password_resets = _InMemoryCollection()
        self.login_logs = _InMemoryCollection()
        self.activity_logs = _InMemoryCollection()


@pytest.fixture()
def client(tmp_path: Path, monkeypatch):
    settings = get_settings()
    settings.UPLOAD_DIR = tmp_path / "uploads"
    settings.CLEANED_DIR = tmp_path / "cleaned"
    settings.REPORTS_DIR = tmp_path / "reports"
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    settings.CLEANED_DIR.mkdir(parents=True, exist_ok=True)
    settings.REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    async def _noop():
        return None

    monkeypatch.setattr(main_mod, "connect_to_mongo", _noop)
    monkeypatch.setattr(main_mod, "close_mongo_connection", _noop)

    fake_db = _InMemoryDatabase()
    app.dependency_overrides[get_db] = lambda: fake_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def _register_and_auth(client: TestClient, email: str = "doctor@example.com", name: str = "Dr. Ada") -> Dict[str, str]:
    res = client.post(
        "/api/auth/register",
        json={
            "name": name,
            "email": email,
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    assert res.status_code == 201, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _sample_csv_bytes() -> bytes:
    df = pd.DataFrame({
        "Age": [22, 25, 29, 31, None, 28, 35, 35, 190, 27, 24, 26],
        "Salary": [40000, 45000, 52000, 58000, 61000, None, 72000, 72000, 75000, 50000, 46000, 48000],
        "Gender": ["Male", "female ", "MALE", "Female", "Male", "Female", "Female", "Female", "Male", "Female", "Male", "Female"],
        "ConstantCol": ["active"] * 12,
    })
    # Add an exact duplicate row (row index 6 & 7 are already identical: 35, 72000, Female, active)
    return df.to_csv(index=False).encode("utf-8")


def test_health_and_branding(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert "DataDoctor" in body["app"]
    assert "DataPilot" not in json.dumps(body)


def test_auth_full_lifecycle(client: TestClient, monkeypatch):
    import smtplib
    from unittest.mock import MagicMock

    headers = _register_and_auth(client, "alice@datadoctor.ai", "Alice")
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "alice@datadoctor.ai"

    # Update profile
    upd = client.put("/api/auth/me", headers=headers, json={"name": "Dr. Alice", "ai_provider": "groq"})
    assert upd.status_code == 200
    assert upd.json()["name"] == "Dr. Alice"
    assert upd.json()["ai_provider"] == "groq"

    # 1. Forgot password via SMTP (mocked smtplib.SMTP): token must NOT be exposed in HTTP response
    mock_smtp_instance = MagicMock()
    mock_smtp_cm = MagicMock()
    mock_smtp_cm.__enter__.return_value = mock_smtp_instance
    mock_smtp_cls = MagicMock(return_value=mock_smtp_cm)
    monkeypatch.setattr(smtplib, "SMTP", mock_smtp_cls)

    fp_smtp = client.post("/api/auth/forgot-password", json={"email": "alice@datadoctor.ai"})
    assert fp_smtp.status_code == 200
    assert fp_smtp.json()["email_sent"] is True
    assert "reset_token" not in fp_smtp.json()
    mock_smtp_instance.starttls.assert_called_once()
    mock_smtp_instance.login.assert_called_once()
    mock_smtp_instance.send_message.assert_called_once()
    sent_msg = mock_smtp_instance.send_message.call_args[0][0]
    assert sent_msg["To"] == "alice@datadoctor.ai"
    assert "DataDoctor AI" in sent_msg["Subject"]

    # 2. Forgot password fallback when SMTP is unconfigured
    settings = get_settings()
    old_user, old_pass = settings.SMTP_USERNAME, settings.SMTP_PASSWORD
    settings.SMTP_USERNAME = ""
    settings.SMTP_PASSWORD = ""
    try:
        fp = client.post("/api/auth/forgot-password", json={"email": "alice@datadoctor.ai"})
        assert fp.status_code == 200
        assert fp.json()["email_sent"] is False
        reset_token = fp.json()["reset_token"]
    finally:
        settings.SMTP_USERNAME = old_user
        settings.SMTP_PASSWORD = old_pass

    rp = client.post(
        "/api/auth/reset-password",
        json={"token": reset_token, "new_password": "NewPassword99!", "confirm_password": "NewPassword99!"},
    )
    assert rp.status_code == 200

    login = client.post("/api/auth/login", json={"email": "alice@datadoctor.ai", "password": "NewPassword99!"})
    assert login.status_code == 200
    assert "access_token" in login.json()

    # Unauthorized request blocked
    assert client.get("/api/datasets/").status_code == 401


def test_demo_user_login_and_dev_only_guard(client: TestClient):
    settings = get_settings()

    # Demo user must NOT be auto-seeded when ENVIRONMENT != "development"
    old_env = settings.ENVIRONMENT
    settings.ENVIRONMENT = "production"
    try:
        prod_login = client.post(
            "/api/auth/login",
            json={"email": "example123@gmail.com", "password": "example123"},
        )
        assert prod_login.status_code == 401
    finally:
        settings.ENVIRONMENT = old_env

    # Wrong password rejected even in development
    bad_demo = client.post(
        "/api/auth/login",
        json={"email": "example123@gmail.com", "password": "wrongpassword"},
    )
    assert bad_demo.status_code == 401

    # Valid demo credentials succeed in development and authenticate normally
    ok_demo = client.post(
        "/api/auth/login",
        json={"email": "example123@gmail.com", "password": "example123"},
    )
    assert ok_demo.status_code == 200
    assert ok_demo.json()["user"]["email"] == "example123@gmail.com"
    assert "access_token" in ok_demo.json()


def test_upload_formats_validation_and_user_isolation(client: TestClient):
    headers_a = _register_and_auth(client, "usera@datadoctor.ai", "User A")
    headers_b = _register_and_auth(client, "userb@datadoctor.ai", "User B")

    # Invalid extension
    bad = client.post(
        "/api/datasets/upload",
        headers=headers_a,
        files={"file": ("malware.exe", b"mz", "application/octet-stream")},
    )
    assert bad.status_code == 400

    # Empty file
    empty = client.post(
        "/api/datasets/upload",
        headers=headers_a,
        files={"file": ("empty.csv", b"", "text/csv")},
    )
    assert empty.status_code == 400

    # Valid CSV
    up_csv = client.post(
        "/api/datasets/upload",
        headers=headers_a,
        files={"file": ("patients.csv", _sample_csv_bytes(), "text/csv")},
    )
    assert up_csv.status_code == 201, up_csv.text
    ds_id = up_csv.json()["dataset"]["id"]

    # Valid JSON
    json_bytes = json.dumps([{"a": 1, "b": "x"}, {"a": 2, "b": "y"}]).encode("utf-8")
    up_json = client.post(
        "/api/datasets/upload",
        headers=headers_a,
        files={"file": ("records.json", json_bytes, "application/json")},
    )
    assert up_json.status_code == 201

    # Valid XLSX
    xlsx_buf = io.BytesIO()
    pd.DataFrame({"x": [1, 2, 3], "y": ["a", "b", "c"]}).to_excel(xlsx_buf, index=False, engine="openpyxl")
    up_xlsx = client.post(
        "/api/datasets/upload",
        headers=headers_a,
        files={"file": ("sheet.xlsx", xlsx_buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert up_xlsx.status_code == 201

    # User B cannot access User A's dataset
    assert client.get(f"/api/datasets/{ds_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/datasets/{ds_id}/preview", headers=headers_b).status_code == 404
    assert client.delete(f"/api/datasets/{ds_id}", headers=headers_b).status_code == 404


def test_eda_quality_cleaning_viz_ai_reports_and_dashboard(client: TestClient):
    headers = _register_and_auth(client, "analyst@datadoctor.ai", "Lead Analyst")
    up = client.post(
        "/api/datasets/upload",
        headers=headers,
        files={"file": ("health_cohort.csv", _sample_csv_bytes(), "text/csv")},
    )
    ds_id = up.json()["dataset"]["id"]

    # 1. EDA & Quality Inspection
    an = client.post(f"/api/analysis/{ds_id}", headers=headers)
    assert an.status_code == 200, an.text
    an_data = an.json()
    assert an_data["eda"]["overview"]["total_rows"] == 12
    assert an_data["eda"]["overview"]["duplicate_rows"] >= 1
    assert 0 <= an_data["quality"]["quality_score"] <= 100
    assert an_data["quality"]["total_issues"] >= 4
    issue_names = [i["issue_name"] for i in an_data["quality"]["issues"]]
    assert "Missing Values" in issue_names
    assert "Duplicate Records" in issue_names
    assert "Constant Column (Zero Variance)" in issue_names

    # 2. Cleaning Preview (must not persist)
    prev = client.post(
        f"/api/cleaning/{ds_id}",
        headers=headers,
        json={
            "preview_only": True,
            "numeric_impute": "median",
            "categorical_impute": "mode",
            "remove_duplicates": True,
            "outlier_method": "iqr",
            "outlier_action": "cap",
            "trim_whitespace": True,
            "normalize_case": "title",
            "drop_constant_columns": True,
        },
    )
    assert prev.status_code == 200
    assert prev.json()["after"]["missing_values"] == 0
    assert prev.json()["after"]["duplicate_rows"] == 0
    assert "ConstantCol" not in prev.json()["columns"]

    # 3. Apply Cleaning & Download
    clean_res = client.post(
        f"/api/cleaning/{ds_id}",
        headers=headers,
        json={
            "preview_only": False,
            "numeric_impute": "median",
            "categorical_impute": "mode",
            "remove_duplicates": True,
            "outlier_method": "iqr",
            "outlier_action": "cap",
            "trim_whitespace": True,
            "normalize_case": "title",
            "drop_constant_columns": True,
        },
    )
    assert clean_res.status_code == 200
    assert clean_res.json()["post_cleaning_quality_score"] >= an_data["quality"]["quality_score"]

    dl_clean = client.get(f"/api/cleaning/{ds_id}/download?format=csv", headers=headers)
    assert dl_clean.status_code == 200
    assert b"Age,Salary,Gender" in dl_clean.content

    # 4. Visualizations (all 10 chart types)
    chart_cases = [
        {"chart_type": "bar", "x_col": "Gender", "y_col": "Salary"},
        {"chart_type": "line", "x_col": "Age", "y_col": "Salary"},
        {"chart_type": "pie", "x_col": "Gender"},
        {"chart_type": "histogram", "x_col": "Age"},
        {"chart_type": "scatter", "x_col": "Age", "y_col": "Salary", "group_by": "Gender"},
        {"chart_type": "box", "x_col": "Gender", "y_col": "Salary"},
        {"chart_type": "violin", "x_col": "Gender", "y_col": "Salary"},
        {"chart_type": "heatmap"},
        {"chart_type": "missing"},
        {"chart_type": "distribution", "x_col": "Salary"},
    ]
    for payload in chart_cases:
        viz = client.post(f"/api/visualization/{ds_id}", headers=headers, json=payload)
        assert viz.status_code == 200, f"{payload} failed: {viz.text}"
        assert "data" in viz.json()["figure"]

    # 5. AI Assistant (rule-based fallback when no key)
    ai_res = client.post(
        "/api/ai/ask",
        headers=headers,
        json={"dataset_id": ds_id, "question": "What are the main problems in my dataset?", "provider": "openai"},
    )
    assert ai_res.status_code == 200
    assert ai_res.json()["mode"] == "rule-based"
    assert "Quality Score" in ai_res.json()["answer"]

    # 6. Reports (HTML + PDF + XLSX)
    for fmt in ("html", "pdf", "cleaned_xlsx"):
        rep = client.post(f"/api/reports/{ds_id}/generate", headers=headers, json={"format": fmt})
        assert rep.status_code == 200, rep.text
        rep_id = rep.json()["id"]
        dl = client.get(f"/api/reports/{rep_id}/download", headers=headers)
        assert dl.status_code == 200
        if fmt == "html":
            assert b"DataDoctor AI" in dl.content
            assert b"DataPilot" not in dl.content
        elif fmt == "pdf":
            assert dl.content.startswith(b"%PDF")

    # 7. Dashboard & Audit History
    dash = client.get("/api/dashboard/stats", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["kpis"]["total_datasets"] == 1
    assert dash.json()["kpis"]["total_analyzed"] == 1
    assert dash.json()["kpis"]["total_cleaned"] == 1

    audit = client.get("/api/audit/", headers=headers)
    assert audit.status_code == 200
    actions = {item["action"] for item in audit.json()}
    assert {"UPLOAD", "ANALYZE", "CLEAN", "REPORT_GENERATE"}.issubset(actions)


def test_drift_timeseries_and_ml_diagnostics(client: TestClient):
    headers = _register_and_auth(client, "ml@datadoctor.ai", "ML Eng")

    train_csv = pd.DataFrame({
        "Age": [20, 22, 23, 21, 24, 25],
        "Plan": ["Basic", "Basic", "Pro", "Basic", "Pro", "Basic"],
    }).to_csv(index=False).encode("utf-8")
    test_csv = pd.DataFrame({
        "Age": [60, 62, 65, 58, 63, 61],
        "Plan": ["Enterprise", "Enterprise", "Enterprise", "Pro", "Enterprise", "Enterprise"],
    }).to_csv(index=False).encode("utf-8")
    ts_csv = pd.DataFrame({
        "Date": ["2025-01-01", "2025-01-02", "2025-01-03", "2025-01-05", "2025-01-06"],
        "Revenue": [100, 120, 140, 180, 210],
    }).to_csv(index=False).encode("utf-8")

    tr_id = client.post("/api/datasets/upload", headers=headers, files={"file": ("train.csv", train_csv, "text/csv")}).json()["dataset"]["id"]
    te_id = client.post("/api/datasets/upload", headers=headers, files={"file": ("test.csv", test_csv, "text/csv")}).json()["dataset"]["id"]
    ts_id = client.post("/api/datasets/upload", headers=headers, files={"file": ("sales.csv", ts_csv, "text/csv")}).json()["dataset"]["id"]

    # Drift detection
    drift = client.post(
        "/api/drift/compare",
        headers=headers,
        json={"train_dataset_id": tr_id, "test_dataset_id": te_id, "threshold": 0.1},
    )
    assert drift.status_code == 200
    assert drift.json()["affected_features_count"] == 2
    assert drift.json()["drift_score"] > 0

    # Time-series profiling
    cols = client.get(f"/api/timeseries/{ts_id}/columns", headers=headers)
    assert "Date" in cols.json()["date_candidates"]
    ts_res = client.post(
        "/api/timeseries/profile",
        headers=headers,
        json={"dataset_id": ts_id, "date_col": "Date", "value_col": "Revenue"},
    )
    assert ts_res.status_code == 200
    assert ts_res.json()["frequency_label"] == "daily"
    assert ts_res.json()["gap_count"] == 1
    assert ts_res.json()["trend"] == "upward"

    # ML diagnostics
    clf = client.post(
        "/api/diagnostics/classification",
        headers=headers,
        json={"y_true": [1, 0, 1, 1, 0], "y_pred": [1, 0, 1, 0, 0], "train_score": 0.95, "test_score": 0.72},
    )
    assert clf.status_code == 200
    assert "confusion_matrix" in clf.json()["metrics"]
    assert clf.json()["fit_diagnosis"]["status"] == "overfitting"

    reg = client.post(
        "/api/diagnostics/regression",
        headers=headers,
        json={"y_true": [10.0, 20.0, 30.0], "y_pred": [11.0, 19.0, 31.0]},
    )
    assert reg.status_code == 200
    assert reg.json()["metrics"]["r2"] > 0.95


def test_admin_seeding_rbac_and_security(client: TestClient):
    import asyncio
    from app.database import seed_admin_user

    fake_db = app.dependency_overrides[get_db]()

    # 1. Seed admin once (idempotent)
    asyncio.run(seed_admin_user(fake_db))
    asyncio.run(seed_admin_user(fake_db))
    admins = [u for u in fake_db.users.docs if u.get("role") == "admin"]
    assert len(admins) == 1
    assert admins[0]["email"] == "admin@gmail.com"
    assert admins[0]["password_hash"] != "admin123"

    # 2. Unauthenticated admin endpoints return 401
    assert client.get("/api/admin/dashboard/stats").status_code == 401
    assert client.get("/api/admin/users").status_code == 401

    # 3. Normal user registration assigns 'user' role even if extra fields sent, and cannot access admin routes (403)
    reg_res = client.post(
        "/api/auth/register",
        json={
            "name": "Normal User",
            "email": "normal@datadoctor.ai",
            "password": "UserPass123!",
            "confirm_password": "UserPass123!",
            "role": "admin",
        },
    )
    assert reg_res.status_code == 201
    assert reg_res.json()["user"]["role"] == "user"
    user_headers = {"Authorization": f"Bearer {reg_res.json()['access_token']}"}

    assert client.get("/api/admin/dashboard/stats", headers=user_headers).status_code == 403
    assert client.get("/api/admin/users", headers=user_headers).status_code == 403

    # Normal user attempting admin login is rejected with 403 and flagged suspicious
    non_admin_attempt = client.post(
        "/api/auth/admin/login",
        json={"email": "normal@datadoctor.ai", "password": "UserPass123!"},
    )
    assert non_admin_attempt.status_code == 403

    # 4. Admin login succeeds
    admin_res = client.post(
        "/api/auth/admin/login",
        json={"email": "admin@gmail.com", "password": "admin123"},
    )
    assert admin_res.status_code == 200
    assert admin_res.json()["user"]["role"] == "admin"
    assert admin_res.json()["user"]["must_change_password"] is True


def test_admin_monitoring_user_dataset_and_analytics(client: TestClient):
    # Register a normal user and upload/analyze a dataset
    user_headers = _register_and_auth(client, "monitored@datadoctor.ai", "Monitored User")
    up = client.post(
        "/api/datasets/upload",
        headers=user_headers,
        files={"file": ("cohort.csv", _sample_csv_bytes(), "text/csv")},
    )
    assert up.status_code == 201
    ds_id = up.json()["dataset"]["id"]
    assert client.post(f"/api/analysis/{ds_id}", headers=user_headers).status_code == 200
    assert client.post(f"/api/visualization/{ds_id}", headers=user_headers, json={"chart_type": "missing"}).status_code == 200

    # Trigger 3 failed login attempts to verify 'suspicious' detection
    for _ in range(3):
        bad = client.post("/api/auth/login", json={"email": "monitored@datadoctor.ai", "password": "wrong"})
        assert bad.status_code == 401

    # Admin login
    admin_login = client.post("/api/auth/admin/login", json={"email": "admin@gmail.com", "password": "admin123"})
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    admin_id = admin_login.json()["user"]["id"]

    # Dashboard stats reflect real MongoDB counts
    stats = client.get("/api/admin/dashboard/stats", headers=admin_headers)
    assert stats.status_code == 200
    kpis = stats.json()["kpis"]
    assert kpis["total_registered_users"] == 2
    assert kpis["total_datasets_uploaded"] == 1
    assert kpis["total_datasets_analyzed"] == 1
    assert kpis["failed_login_attempts"] == 3
    assert kpis["suspicious_login_attempts"] >= 1

    # User list never exposes password_hash
    users_res = client.get("/api/admin/users?q=monitored", headers=admin_headers)
    assert users_res.status_code == 200
    assert len(users_res.json()["items"]) == 1
    target_user = users_res.json()["items"][0]
    assert "password_hash" not in target_user
    assert target_user["datasets_count"] == 1

    # User detail
    detail = client.get(f"/api/admin/users/{target_user['id']}", headers=admin_headers)
    assert detail.status_code == 200
    assert detail.json()["user"]["analyses_count"] == 1

    # Deactivate user blocks login AND existing JWT
    deact = client.patch(
        f"/api/admin/users/{target_user['id']}/status",
        headers=admin_headers,
        json={"account_status": "inactive"},
    )
    assert deact.status_code == 200
    assert client.get("/api/auth/me", headers=user_headers).status_code == 403
    assert client.post("/api/auth/login", json={"email": "monitored@datadoctor.ai", "password": "Password123!"}).status_code == 403

    # Reactivate user restores access
    react = client.patch(
        f"/api/admin/users/{target_user['id']}/status",
        headers=admin_headers,
        json={"account_status": "active"},
    )
    assert react.status_code == 200
    assert client.post("/api/auth/login", json={"email": "monitored@datadoctor.ai", "password": "Password123!"}).status_code == 200

    # Admin cannot deactivate or delete self
    assert client.patch(f"/api/admin/users/{admin_id}/status", headers=admin_headers, json={"account_status": "inactive"}).status_code == 400
    assert client.delete(f"/api/admin/users/{admin_id}", headers=admin_headers).status_code == 400

    # Login logs & stats
    llogs = client.get("/api/admin/login-logs", headers=admin_headers)
    assert llogs.status_code == 200
    assert any(l["status"] == "suspicious" for l in llogs.json()["items"])
    lstats = client.get("/api/admin/login-logs/stats", headers=admin_headers)
    assert lstats.status_code == 200
    assert lstats.json()["suspicious_attempts"] >= 1

    # Activity logs
    alogs = client.get("/api/admin/activity-logs", headers=admin_headers)
    assert alogs.status_code == 200
    actions = {a["action"] for a in alogs.json()["items"]}
    assert {"UPLOAD", "ANALYZE", "VISUALIZATION_GENERATE", "ADMIN_LOGIN"}.issubset(actions)

    # Dataset monitoring + delete
    ads = client.get("/api/admin/datasets", headers=admin_headers)
    assert ads.status_code == 200
    assert len(ads.json()["items"]) == 1
    assert ads.json()["items"][0]["uploaded_by_email"] == "monitored@datadoctor.ai"

    # System analytics
    ana = client.get("/api/admin/analytics?range=30d", headers=admin_headers)
    assert ana.status_code == 200
    for key in (
        "user_registration_trends",
        "daily_login_activity",
        "login_outcome_breakdown",
        "dataset_upload_trends",
        "analysis_activity",
        "cleaning_activity",
        "user_activity_distribution",
        "application_usage_trends",
    ):
        assert key in ana.json()

    # Admin profile password update
    prof_upd = client.patch(
        "/api/admin/profile",
        headers=admin_headers,
        json={
            "name": "Lead Admin",
            "current_password": "admin123",
            "new_password": "StrongAdminPass99!",
            "confirm_password": "StrongAdminPass99!",
        },
    )
    assert prof_upd.status_code == 200
    assert prof_upd.json()["profile"]["must_change_password"] is False

    # Admin delete dataset & user
    assert client.delete(f"/api/admin/datasets/{ds_id}", headers=admin_headers).status_code == 200
    assert client.delete(f"/api/admin/users/{target_user['id']}", headers=admin_headers).status_code == 200


def test_ollama_ai_routes_errors_and_ownership(client: TestClient, monkeypatch):
    import httpx
    from app.services import ai_service

    headers_a = _register_and_auth(client, "ollie@datadoctor.ai", "Ollie")
    headers_b = _register_and_auth(client, "bob@datadoctor.ai", "Bob")

    up = client.post(
        "/api/datasets/upload",
        headers=headers_a,
        files={"file": ("metrics.csv", _sample_csv_bytes(), "text/csv")},
    )
    assert up.status_code == 201
    ds_id = up.json()["dataset"]["id"]

    # 1. Unauthenticated blocked
    assert client.get("/api/ai/status").status_code == 401
    assert client.post("/api/ai/chat", json={"message": "hello"}).status_code == 401

    # 2. Validation errors
    assert client.post("/api/ai/chat", headers=headers_a, json={"message": ""}).status_code == 422

    # 3. Ownership isolation (User B cannot access User A's dataset)
    assert client.post(
        "/api/ai/dataset-chat",
        headers=headers_b,
        json={"dataset_id": ds_id, "message": "Analyze this"},
    ).status_code == 404

    # 4. Disconnected Ollama handling
    class _DisconnectedClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, *args, **kwargs):
            raise httpx.ConnectError("Connection refused")

        async def post(self, *args, **kwargs):
            raise httpx.ConnectError("Connection refused")

    monkeypatch.setattr(ai_service.httpx, "AsyncClient", _DisconnectedClient)
    st_disc = client.get("/api/ai/status", headers=headers_a)
    assert st_disc.status_code == 200
    assert st_disc.json()["status"] == "DISCONNECTED"
    assert client.get("/api/ai/models", headers=headers_a).status_code == 503
    assert client.post("/api/ai/chat", headers=headers_a, json={"message": "Explain EDA"}).status_code == 503

    # 5. Connected Ollama + missing model vs available model + history
    captured_payloads = []

    class _MockResp:
        def __init__(self, status_code: int, payload: Dict[str, Any]):
            self.status_code = status_code
            self._payload = payload
            self.text = json.dumps(payload)

        def raise_for_status(self):
            if self.status_code >= 400:
                raise httpx.HTTPStatusError("err", request=None, response=self)

        def json(self):
            return self._payload

    class _ConnectedClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, url, *args, **kwargs):
            return _MockResp(200, {"models": [{"name": "llama3.2:latest", "size": 2000, "details": {"parameter_size": "3.2B", "family": "llama"}}]})

        async def post(self, url, json=None, *args, **kwargs):
            captured_payloads.append(json)
            if json and json.get("model") == "missing-model":
                return _MockResp(404, {"error": "model not found"})
            return _MockResp(200, {"model": "llama3.2:latest", "message": {"role": "assistant", "content": "Age and Salary contain missing values."}})

    monkeypatch.setattr(ai_service.httpx, "AsyncClient", _ConnectedClient)

    st_ok = client.get("/api/ai/status", headers=headers_a)
    assert st_ok.status_code == 200
    assert st_ok.json()["status"] == "CONNECTED"

    st_missing = client.get("/api/ai/status?model=missing-model", headers=headers_a)
    assert st_missing.status_code == 200
    assert st_missing.json()["status"] == "MODEL NOT FOUND"

    chat_missing = client.post("/api/ai/chat", headers=headers_a, json={"message": "Hi", "model": "missing-model"})
    assert chat_missing.status_code == 404

    ds_chat = client.post(
        "/api/ai/dataset-chat",
        headers=headers_a,
        json={
            "dataset_id": ds_id,
            "message": "Which columns contain missing values?",
            "history": [
                {"role": "user", "content": "Analyze my dataset."},
                {"role": "assistant", "content": "It has 12 rows and 4 columns."},
            ],
        },
    )
    assert ds_chat.status_code == 200
    assert "Age and Salary" in ds_chat.json()["answer"]
    assert ds_chat.json()["dataset_name"] == "metrics.csv"
    # Verify metadata snapshot & conversation history were sent, and NO raw rows
    sent_msgs = captured_payloads[-1]["messages"]
    assert sent_msgs[0]["role"] == "system"
    assert "metrics.csv" in sent_msgs[0]["content"]
    assert "Data Quality Score:" in sent_msgs[0]["content"]
    assert "female " not in sent_msgs[0]["content"]  # raw row value with whitespace is not transmitted
    assert any(m["content"] == "Analyze my dataset." for m in sent_msgs)

    rec = client.post("/api/ai/recommendations", headers=headers_a, json={"dataset_id": ds_id})
    assert rec.status_code == 200
    assert rec.json()["provider"] == "ollama"


def test_cleaning_regression_edge_cases_and_api(client: TestClient):
    """Regression coverage for StringDtype label encoding, inf values, nullable Int64, and mixed Excel object columns."""
    from app.models.dataset import CleaningOptionsRequest
    from app.services.cleaning_service import execute_cleaning
    from app.services.eda_service import run_eda
    from app.services.quality_service import inspect_data_quality

    # 1. Pandas StringDtype label encoding + standard scaling + mixed object columns (e.g. from Excel)
    mixed_df = pd.DataFrame({
        "Region": pd.Series(["Asia", "Europe", None, "Americas"], dtype="string"),
        "MixedCol": pd.Series(["Make", 66, "Country", 46], dtype="object"),
        "Ratio": [1.5, np.inf, 2.5, -np.inf],
        "Count": pd.Series([1, 2, pd.NA, 5], dtype="Int64"),
    })
    cleaned_lbl, _ = execute_cleaning(
        mixed_df,
        CleaningOptionsRequest(
            numeric_impute="mean",
            categorical_impute="none",
            encode_categoricals="label",
            scale_numerics="standard",
        ),
    )
    assert pd.api.types.is_numeric_dtype(cleaned_lbl["Region"])
    assert pd.api.types.is_numeric_dtype(cleaned_lbl["MixedCol"])
    assert np.isfinite(cleaned_lbl["Ratio"]).all()
    assert cleaned_lbl["Count"].isna().sum() == 0

    # 2. np.inf with KNN imputation and IQR capping on nullable Int64
    inf_df = pd.DataFrame({
        "Metric": [10.0, 20.0, np.inf, np.nan, 40.0],
        "Score": pd.Series([1, 2, 3, 5, 100], dtype="Int64"),
    })
    cleaned_knn, _ = execute_cleaning(
        inf_df,
        CleaningOptionsRequest(
            numeric_impute="knn",
            outlier_method="iqr",
            outlier_action="cap",
            scale_numerics="minmax",
        ),
    )
    assert np.isfinite(cleaned_knn["Metric"]).all()
    assert np.isfinite(cleaned_knn["Score"]).all()

    # 3. Mixed-type object column survives default cleaning + EDA without ArrowTypeError
    excel_like_df = pd.DataFrame({
        "Unnamed: 1": pd.Series(["Make", "Make", 66, 42], dtype="object"),
        "Ratio": [1.0, 2.0, np.inf, 4.0],
    })
    cleaned_mix, _ = execute_cleaning(excel_like_df, CleaningOptionsRequest())
    eda_mix = run_eda(cleaned_mix)
    quality_mix = inspect_data_quality(cleaned_mix, eda_mix)
    assert quality_mix["quality_score"] >= 0

    # 4. API end-to-end: CSV with inf + string categoricals through POST /api/cleaning/{id}
    headers = _register_and_auth(client, email="cleanfix@example.com", name="Clean Fix")
    csv_bytes = (
        "Country,Confirmed,Ratio\n"
        "A,10,1.5\n"
        "B,20,inf\n"
        "C,30,2.5\n"
        "D,40,-inf\n"
    ).encode("utf-8")
    up_res = client.post(
        "/api/datasets/upload",
        headers=headers,
        files={"file": ("rates.csv", csv_bytes, "text/csv")},
    )
    assert up_res.status_code == 201, up_res.text
    ds_id = up_res.json()["dataset"]["id"]

    res_label = client.post(
        f"/api/cleaning/{ds_id}",
        headers=headers,
        json={"encode_categoricals": "label", "scale_numerics": "standard"},
    )
    assert res_label.status_code == 200, res_label.text

    res_onehot = client.post(
        f"/api/cleaning/{ds_id}",
        headers=headers,
        json={"encode_categoricals": "onehot", "scale_numerics": "minmax", "numeric_impute": "none"},
    )
    assert res_onehot.status_code == 200, res_onehot.text

    # 5. API end-to-end: XLSX with mixed int+str object columns through POST /api/cleaning/{id}
    xlsx_buf = io.BytesIO()
    pd.DataFrame({
        "Unnamed: 1": ["Make", "Make", 66, 46],
        "Ratio": [1.0, 2.0, 3.0, 4.0],
    }).to_excel(xlsx_buf, index=False, engine="openpyxl")
    up_xlsx = client.post(
        "/api/datasets/upload",
        headers=headers,
        files={
            "file": (
                "mixed.xlsx",
                xlsx_buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert up_xlsx.status_code == 201, up_xlsx.text
    xlsx_id = up_xlsx.json()["dataset"]["id"]
    res_xlsx_clean = client.post(f"/api/cleaning/{xlsx_id}", headers=headers, json={})
    assert res_xlsx_clean.status_code == 200, res_xlsx_clean.text
