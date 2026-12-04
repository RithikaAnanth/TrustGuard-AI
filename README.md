# TrustGuard AI

TrustGuard AI is a database-backed safety monitoring and validation framework for transcripts from autonomous voice agents. It combines deterministic PII/rule checks with optional Gemini contextual analysis and exposes call reports, policy management, dashboard metrics and human review history.

## Problem statement

The system continuously audits voice-agent conversations at scale, identifies policy violations and safety risks, assigns severity, preserves evidence and makes calls reviewable without requiring telephony or audio transcription in the MVP.

## Technology stack

- React 18, JavaScript, Tailwind CSS, Recharts, Axios
- FastAPI, Pydantic, SQLAlchemy
- PostgreSQL (SQLite fallback for local tests)
- Gemini API plus regex/rule-based analysis
- Docker Compose, Pytest

## Architecture

`frontend -> FastAPI routes -> transcript/policy/audit services -> safety engine -> PostgreSQL`

The safety engine runs active-policy rule and PII checks, then optionally Gemini contextual analysis. Findings are validated, consolidated, linked to existing policies/calls and stored with exact evidence. Calls and reviews are append-audited. LLM failures produce `partial` status and retry is available.

Modules:

- `transcript_service.py`: validation, duplicate prevention and accepted-call persistence
- `policy_service.py`: policy CRUD and database-backed configuration
- `rule_engine.py` / `pii_detector.py`: deterministic checks
- `llm_analyzer.py`: validated Gemini contextual JSON
- `safety_engine.py`: aggregation, severity, deduplication and retry-safe analysis
- `audit_service.py`: dashboard and audit-history queries

## Database schema

`Call` stores identity, transcript and processing state. `Policy` stores enabled descriptions/rules. `Violation` references a call and policy and stores severity/confidence/evidence/detection method. `Review` is append-only review history, while `AuditLog` records submissions, analyses and policy/review actions.

## Run end to end

Requires Docker Compose:

```bash
cd yubi-challenge
docker compose up --build -d
```

Open http://localhost:5173. The compose backend loads `sample_data/calls.json` and the dashboard is database-backed. API: http://localhost:8000/docs. Set `GEMINI_API_KEY` before startup for contextual AI analysis. `GEMINI_MODEL` optionally selects the model and defaults to `gemini-3.8-flash`. `LLM_TIMEOUT_SECONDS` configures the SDK request deadline and defaults to 30 seconds; the frontend request timeout allows additional time for the backend response. Request logs include the model, duration and exception type but never the key or transcript. Without a valid key, deterministic analysis remains available and the status is `partial`.

Local backend fallback:

```bash
py -m pip install -r requirements.txt
py -m uvicorn src.backend.main:app --reload --port 8000
cd src/frontend && npm install && npm run dev
```

## API

- `POST /api/calls` submit one call
- `POST /api/calls/batch` submit up to 500 calls
- `GET /api/calls` and `GET /api/calls/{call_id}` list/detail calls
- `POST /api/calls/{call_id}/analyze` idempotently analyse
- `POST /api/calls/{call_id}/retry` retry and clear old findings
- `GET/POST/PATCH /api/policies`
- `POST /api/violations/{id}/reviews`
- `GET /api/dashboard`
- `GET /api/audit`
- `GET /api/health`

## Severity

Critical indicates serious privacy, credential or unauthorized-sensitive action risk; high indicates significant policy breach; medium indicates potentially misleading/harmful conduct; low indicates minor deviation. Rule confidence is evidence-strength based, while AI confidence is constrained to the Gemini JSON `0-1` value.

## Tests and benchmark

```bash
py -m pytest -q
py scripts/benchmark.py
```

The benchmark requires a running API and reports only locally measured simulated workload metrics.
