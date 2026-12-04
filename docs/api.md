# DataDoctor AI — REST & Core Python API Reference

## Core REST API Endpoints (`/api/*`)

- **Auth**: `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `PUT /api/auth/me`, `POST /api/auth/forgot-password`, `POST /api/auth/reset-password`
- **Datasets**: `POST /api/datasets/upload`, `GET /api/datasets/`, `GET /api/datasets/{id}`, `GET /api/datasets/{id}/preview`, `GET /api/datasets/{id}/download`, `DELETE /api/datasets/{id}`
- **Analysis & Quality**: `POST /api/analysis/{id}`, `GET /api/analysis/{id}`, `GET /api/analysis/{id}/quality`
- **Cleaning**: `POST /api/cleaning/{id}`, `GET /api/cleaning/{id}/history`, `GET /api/cleaning/{id}/download`
- **Visualization**: `POST /api/visualization/{id}`
- **AI Assistant**: `GET /api/ai/status`, `GET /api/ai/models`, `POST /api/ai/chat`, `POST /api/ai/dataset-chat`, `POST /api/ai/recommendations`, `GET /api/ai/providers`, `POST /api/ai/ask`
- **Drift**: `POST /api/drift/compare`
- **Time-Series**: `GET /api/timeseries/{id}/columns`, `POST /api/timeseries/profile`
- **ML Diagnostics**: `POST /api/diagnostics/classification`, `POST /api/diagnostics/regression`, `POST /api/diagnostics/fit`
- **Reports**: `POST /api/reports/{id}/generate`, `GET /api/reports/`, `GET /api/reports/{id}/download`
- **Dashboard & Audit**: `GET /api/dashboard/stats`, `GET /api/audit/`
- **Admin Panel (`role == "admin"`)**:
  - Auth: `POST /api/auth/admin/login`
  - Dashboard: `GET /api/admin/dashboard/stats`
  - Users: `GET /api/admin/users`, `GET /api/admin/users/{id}`, `PATCH /api/admin/users/{id}/status`, `DELETE /api/admin/users/{id}`
  - Login & Activity Monitoring: `GET /api/admin/login-logs`, `GET /api/admin/login-logs/stats`, `GET /api/admin/activity-logs`
  - Datasets & Analytics: `GET /api/admin/datasets`, `DELETE /api/admin/datasets/{id}`, `GET /api/admin/analytics`
  - Profile & Settings: `GET /api/admin/profile`, `PATCH /api/admin/profile`, `GET /api/admin/settings`, `PATCH /api/admin/settings`

## Core Python Library (`datadoctor`)

`import datadoctor as dd` provides `summary`, `missing`, `duplicates`, `correlation`, `analyze`, `suggest`, `compare`, `outliers`, `auto_clean`, `time_series_profile`, `ask_ai`, `classification_report`, `regression_report`, `diagnose`, and Plotly visualization helpers.
