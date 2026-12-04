# DataDoctor AI

> **Your Intelligent Data Health Assistant**

DataDoctor AI is a full-stack, production-quality data analysis and data quality management platform built with **React 18 + Vite + Tailwind CSS**, **FastAPI**, **MongoDB (Motor)**, and a high-speed **Polars / Pandas / Scikit-learn / SciPy / Plotly** core engine.

---

## Core Modules

1. **Authentication & Security** — Registration, login, logout, forgot/reset password, JWT tokens, bcrypt hashing, and strict per-user dataset isolation.
2. **Analytics Dashboard** — Real-time MongoDB-backed KPIs and interactive charts (upload activity, quality score trends, missing value distribution, issue categories, cleaning activity).
3. **Dataset Upload & Management** — Drag-and-drop CSV, Excel (`.xlsx`, `.xls`), and JSON upload with validation, 50 MB size limits, pagination preview, search/filtering, and secure deletion.
4. **Automated EDA & 0–100 Data Quality Score** — Mean, median, mode, std, variance, quartiles, skewness, kurtosis, correlations, outlier detection, constant columns, and Critical/High/Medium/Low issue inspection.
5. **Automatic Data Cleaning Studio** — Missing value handling (row drop, column drop, mean/median/mode/KNN), duplicate removal, IQR/Z-score outlier capping or removal, text trimming & case normalization, label/one-hot encoding, standard/min-max scaling, column rename/type-cast, preview-before-apply, and original dataset preservation.
6. **Interactive Visualizations** — 10 Plotly chart types (Bar, Line, Pie, Histogram, Scatter, Box, Violin, Correlation Heatmap, Missing Values, Distribution) with dynamic axes, grouping, and PNG export.
7. **AI DataDoctor Assistant** — Interchangeable support for **Ollama (local)**, **Google Gemini**, **OpenAI**, **Groq**, and **Anthropic Claude** using a strict **metadata-only** privacy pattern (zero raw rows sent) plus automatic rule-based fallback.
8. **Train/Test Drift Detection** — KS-test for numeric distributions, Jensen-Shannon divergence for categorical distributions, missing-rate deltas, severity levels, and recommended actions.
9. **Time-Series Profiling** — Automatic date column detection, hourly/daily/weekly/monthly frequency classification, gap detection, and trend analysis.
10. **ML Diagnostics** — Classification metrics + Confusion Matrix, Regression metrics (MAE, MSE, RMSE, R², MAPE), and overfitting/underfitting/drift diagnostics.
11. **Reports & Exports** — Downloadable **HTML**, **PDF**, **Cleaned CSV**, and **Cleaned Excel** reports.
12. **Activity History** — Full MongoDB-backed audit trail per user.
13. **DataDoctor Administration (`/admin/login`)** — Dedicated role-based Admin Panel with user management (activate/deactivate/delete), login security monitoring (success/failed/suspicious detection), user activity tracking, dataset metadata monitoring, and date-filtered system analytics.

---

## Quick Start

### 1. Prerequisites
- Python `3.9+`
- Node.js `18+` & `npm`
- MongoDB running locally on `mongodb://localhost:27017` (or set a MongoDB Atlas URI in `backend/.env`)

### 2. Backend Setup (`http://localhost:8000`)

```powershell
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Interactive Swagger docs: `http://localhost:8000/docs`

### 3. Frontend Setup (`http://localhost:3000`)

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000` in your browser.

---

## Running Tests

```powershell
python -m pytest tests/test_analysis.py backend/tests/test_api.py -v
```

For architecture, database schema, and environment configuration details, see:
- [ARCHITECTURE.md](ARCHITECTURE.md)
- [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md)
- [REQUIREMENTS.md](REQUIREMENTS.md)
