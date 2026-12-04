# DataDoctor AI — Requirements & Environment Guide

## System Prerequisites

- **Python**: 3.9+ (tested on Python 3.14.7)
- **Node.js**: 18+ & npm (tested on Node 24.21.0)
- **MongoDB**: Local MongoDB Community Server (`mongodb://localhost:27017`) or MongoDB Atlas cluster URI

## Python Backend Dependencies

See [backend/requirements.txt](backend/requirements.txt):
- Web & API: `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`, `python-multipart`, `slowapi`
- Database: `motor`, `pymongo`
- Security: `python-jose[cryptography]`, `bcrypt`, `email-validator`
- Data & ML: `pandas`, `polars`, `pyarrow`, `numpy`, `scikit-learn`, `scipy`
- Visualization & Exports: `plotly`, `openpyxl`, `xlrd`, `reportlab`
- Optional AI Providers: `openai`, `google-generativeai`, `anthropic`, `groq`, `ollama`
- Testing: `pytest`, `pytest-cov`, `httpx`

## Frontend Dependencies

See [frontend/package.json](frontend/package.json):
- `react` (^18.3.1), `react-dom` (^18.3.1), `react-router-dom`
- `axios`, `react-hot-toast`, `lucide-react`
- `recharts`, `plotly.js-dist-min`
- `tailwindcss`, `postcss`, `autoprefixer`, `vite`

## Environment Variables (`backend/.env`)

```env
APP_NAME=DataDoctor AI
APP_TAGLINE=Your Intelligent Data Health Assistant
ENVIRONMENT=development
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB=datadoctor
JWT_SECRET_KEY=replace-with-a-strong-random-secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
MAX_UPLOAD_SIZE_MB=50
AI_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
OLLAMA_TIMEOUT_SECONDS=60
DEFAULT_AI_PROVIDER=ollama
OPENAI_API_KEY=
GEMINI_API_KEY=
GROQ_API_KEY=
ANTHROPIC_API_KEY=
OLLAMA_HOST=http://localhost:11434
FRONTEND_URL=http://localhost:3000
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@domain.com
SMTP_PASSWORD=your-app-password
SMTP_FROM_EMAIL=your-email@domain.com
SMTP_FROM_NAME=DataDoctor AI
SMTP_USE_TLS=true
```
