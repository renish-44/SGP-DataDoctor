# DataDoctor AI — System Architecture

**Tagline:** Your Intelligent Data Health Assistant

## 1. High-Level Architecture

DataDoctor AI is a modular full-stack platform composed of three layers:

1. **Frontend (`frontend/`)** — React 18, Vite, Tailwind CSS, Axios, React Router DOM, Recharts, Plotly.js, Lucide React, and React Hot Toast (`http://localhost:3000`).
2. **Backend (`backend/`)** — FastAPI, Uvicorn, Pydantic v2, Pandas, Polars, NumPy, Scikit-learn, SciPy, Plotly, ReportLab, and SlowAPI (`http://localhost:8000`).
3. **Database & Storage** — MongoDB via asynchronous Motor driver (`datadoctor` database) for metadata, user accounts, analysis reports, cleaning logs, and audit history; isolated filesystem directories (`backend/uploads/`, `backend/cleaned/`, `backend/reports/`) for raw and processed artifacts.

```
[ React 18 SPA (:3000) ]
          │  Axios + JWT Bearer Token
          ▼
[ FastAPI Backend (:8000) ]
  ├── /api/auth          (JWT, bcrypt, reset tokens)
  ├── /api/datasets      (CSV/XLSX/XLS/JSON upload, preview, ownership)
  ├── /api/analysis      (EDA + 0–100 Data Quality Score)
  ├── /api/cleaning      (Preview & apply cleaning, original preserved)
  ├── /api/visualization (10 interactive Plotly chart specs)
  ├── /api/ai            (Gemini/OpenAI/Groq/Ollama + rule-based fallback)
  ├── /api/drift         (KS-test + Jensen-Shannon divergence)
  ├── /api/timeseries    (Frequency detection, gaps, trend)
  ├── /api/diagnostics   (Classification confusion matrix, Regression, Fit)
  ├── /api/reports       (HTML, PDF, Cleaned CSV, Cleaned Excel)
  ├── /api/dashboard     (User-scoped live MongoDB aggregations)
  └── /api/audit         (User activity trail)
          │
          ├──▶ [ datadoctor Core Engine ] (Polars / Pandas / SciPy / Scikit-learn)
          └──▶ [ MongoDB (datadoctor) ] + [ Isolated User Storage ]
```

## 2. Privacy & Security Design

- **Metadata-Only AI Pattern**: Cloud and local AI providers receive only statistical summaries (column names, types, null rates, mean/std/min/max, correlation pairs, quality issues). Raw dataset rows are never transmitted.
- **Zero Frontend Secrets**: AI API keys are stored/used strictly on the backend and masked on profile reads (`has_api_key: true/false`).
- **Per-User Data Isolation**: All dataset, analysis, cleaning, report, and audit queries filter by authenticated `user_id` (`ObjectId`).
- **Safe File Handling**: Extension allowlist (`.csv`, `.xlsx`, `.xls`, `.json`), 50 MB size limit, filename sanitization, and `Path.resolve()` traversal guards.
- **Original Data Preservation**: Cleaning writes to `backend/cleaned/` and never overwrites `backend/uploads/`.
