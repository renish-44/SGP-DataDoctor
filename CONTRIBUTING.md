# Contributing to DataDoctor AI

Thank you for contributing to **DataDoctor AI** ("Your Intelligent Data Health Assistant").

## Development Setup

1. Install backend dependencies:
   ```powershell
   cd backend
   pip install -r requirements.txt
   ```
2. Install frontend dependencies:
   ```powershell
   cd frontend
   npm install
   ```
3. Run the automated test suite:
   ```powershell
   python -m pytest tests/test_analysis.py backend/tests/test_api.py -v
   ```
4. Build the frontend to verify there are no compilation errors:
   ```powershell
   cd frontend
   npm run build
   ```

## Guidelines
- Keep **DataDoctor AI** branding consistent across UI, API, and docs.
- Never transmit raw dataset rows to external AI providers; send only statistical metadata.
- Add backend API tests in `backend/tests/` for any new endpoints.
