# AI Resume Analyzer

A production-oriented resume and job-description analyzer built with Python,
Streamlit, Gemini, SQLite, and Pytest.

## Current capabilities

- bounded PDF validation and text extraction
- structured Gemini resume and job-description analysis
- deterministic skill aliases and explainable gap scoring
- optional local SQLite history without storing uploaded PDFs
- JSON export
- unit tests, Ruff, mypy, and GitHub Actions CI

## Local development

```bash
python3.12 -m venv .venv
.venv/bin/pip install -e ".[dev]"
cp .env.example .env
# Set GEMINI_API_KEY in .env for live analysis.
.venv/bin/streamlit run app.py
```

Quality checks:

```bash
.venv/bin/pytest --cov=src --cov-report=term-missing
.venv/bin/ruff check .
.venv/bin/mypy src
```

## Privacy and security

Uploaded PDFs are processed in memory and are not persisted by the application.
Only structured results are saved when the user selects the local-history option.
API keys must be supplied through environment variables or deployment secrets.
The application enforces upload size and page-count limits and does not log
resume or job-description contents.

The analysis is advisory and must not be used as an automated employment
decision. For multi-user deployment, replace SQLite with a managed database and
add authentication, authorization, encryption, retention controls, and rate
limiting.

## Docker

```bash
docker build -t ai-resume-analyzer .
docker run --rm -p 8501:8501 -e GEMINI_API_KEY=your-key ai-resume-analyzer
```

SQLite data is local to the container unless a volume is mounted at `/app/data`.
