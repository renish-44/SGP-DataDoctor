# DataDoctor AI — MongoDB Database Schema

**Database Name:** `datadoctor` (via `motor.motor_asyncio.AsyncIOMotorClient`)

## Collections

### 1. `users`
- `_id`: ObjectId
- `name`: string
- `email`: string (**unique index**)
- `password_hash`: string (bcrypt)
- `role`: string (`"user"` | `"admin"`)
- `account_status`: string (`"active"` | `"inactive"`)
- `ai_provider`: string (`"ollama"` | `"gemini"` | `"openai"` | `"groq"` | `"claude"`)
- `ai_model`: string | null
- `ai_api_key`: string | null (server-side only)
- `must_change_password`: bool (flagged when initial admin default password is active)
- `last_login`: datetime | null
- `created_at`: datetime (UTC)

### 2. `datasets`
Index: `(user_id, uploaded_at DESC)`
- `_id`: ObjectId
- `user_id`: ObjectId (references `users._id`)
- `filename`: string (UUID-prefixed storage name)
- `original_filename`: string
- `file_format`: string (`"csv"` | `"xlsx"` | `"xls"` | `"json"`)
- `file_path`: string
- `cleaned_file_path`: string | null
- `file_size_bytes`: int
- `total_rows`: int
- `total_columns`: int
- `columns`: string[]
- `dtypes`: object (`{col: dtype}`)
- `uploaded_at`: datetime
- `analysis_status`: string (`"pending"` | `"completed"`)
- `cleaning_status`: string (`"not_cleaned"` | `"cleaned"`)
- `quality_score`: float | null
- `issues_count`: int

### 3. `analysis_reports`
Index: `(user_id, dataset_id, created_at DESC)`
- `_id`: ObjectId
- `user_id`: ObjectId
- `dataset_id`: ObjectId
- `dataset_name`: string
- `dataset_summary`: object (overview metrics)
- `eda`: object (full column stats, numeric/categorical summaries, correlations, outliers)
- `quality_score`: float (0–100)
- `health_status`: string (`"Excellent"` | `"Good"` | `"Fair"` | `"Critical"`)
- `quality_report`: object (penalty breakdown + severity-tagged issues)
- `missing_values`: array
- `duplicates`: object
- `outliers`: array
- `correlations`: object
- `recommendations`: string[]
- `created_at`: datetime

### 4. `cleaning_jobs`
Index: `(user_id, dataset_id, created_at DESC)`
- `_id`: ObjectId
- `user_id`: ObjectId
- `dataset_id`: ObjectId
- `dataset_name`: string
- `cleaning_operations`: object (selected options)
- `changes_log`: array (`{operation, column, details}`)
- `before`: object (`{rows, columns, missing_values, duplicate_rows}`)
- `after`: object (`{rows, columns, missing_values, duplicate_rows}`)
- `post_cleaning_quality_score`: float
- `original_file_path`: string
- `cleaned_file_path`: string
- `created_at`: datetime

### 5. `reports`
Index: `(user_id, created_at DESC)`
- `_id`: ObjectId
- `user_id`: ObjectId
- `dataset_id`: ObjectId
- `dataset_name`: string
- `format`: string (`"html"` | `"pdf"` | `"cleaned_csv"` | `"cleaned_xlsx"`)
- `filename`: string
- `file_path`: string
- `file_size_bytes`: int
- `quality_score`: float | null
- `created_at`: datetime

### 6. `audit_reports`
Index: `(user_id, timestamp DESC)`
- `_id`: ObjectId
- `user_id`: ObjectId
- `dataset_id`: ObjectId | null
- `dataset_name`: string | null
- `action`: string (`REGISTER`, `LOGIN`, `LOGOUT`, `UPLOAD`, `ANALYZE`, `CLEAN`, `REPORT_GENERATE`, `DRIFT_COMPARE`, `TIMESERIES_PROFILE`, `AI_ASK`, `DELETE`, `RESET_PASSWORD`, `UPDATE_SETTINGS`)
- `details`: object
- `timestamp`: datetime

### 7. `password_resets`
Index: `token` (**unique index**)
- `_id`: ObjectId
- `user_id`: ObjectId
- `email`: string
- `token`: string
- `used`: bool
- `expires_at`: datetime
- `created_at`: datetime

### 8. `login_logs`
Indexes: `(timestamp DESC)`, `(email, timestamp DESC)`, `(status, timestamp DESC)`, `(user_id, timestamp DESC)`, TTL on `timestamp` (`LOGIN_LOG_RETENTION_DAYS`)
- `_id`: ObjectId
- `user_id`: ObjectId | null
- `email`: string
- `status`: string (`"success"` | `"failed"` | `"suspicious"`)
- `event_type`: string (`"user_login"` | `"admin_login"`)
- `ip_address`: string (privacy-truncated)
- `browser`: string
- `device`: string
- `reason`: string | null
- `timestamp`: datetime

### 9. `activity_logs`
Indexes: `(timestamp DESC)`, `(user_id, timestamp DESC)`, `(action, timestamp DESC)`
- `_id`: ObjectId
- `user_id`: ObjectId
- `user_name`: string
- `action`: string (`REGISTER`, `LOGIN`, `ADMIN_LOGIN`, `LOGOUT`, `UPLOAD`, `ANALYZE`, `CLEAN`, `VISUALIZATION_GENERATE`, `AI_ASK`, `REPORT_GENERATE`, `DELETE`, `ADMIN_*`)
- `description`: string
- `dataset_id`: ObjectId | null
- `dataset_name`: string | null
- `status`: string (`"success"` | `"failed"`)
- `timestamp`: datetime
