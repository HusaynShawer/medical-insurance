# Refactor Progress — Smart Insurance Medical Booking

This file tracks the refactor + evaluation-feature work so the task can be resumed
in a new session if the current one ends.

## Goal

1. Refactor the FastAPI + SQLAlchemy + Gemini project (remove duplicates, fix bugs,
   use a proper config/settings layer driven by `GEMINI_API_KEY`).
2. Add an **evaluation feature** that benchmarks the booking agent and produces
   Markdown/JSON results that can be shown on a CV.
3. Enhance the agent results (better symptom matching, smarter doctor search,
   safer tool execution, clearer Arabic prompt).
4. Run on PostgreSQL (using the local `pgvector/pgvector:pg16` image) and evaluate
   model answers with Gemini-as-a-judge + keyword/fact coverage metrics.

## Environment / Setup

- Python 3.12 is available at `/usr/bin/python3.12` (system Python 3.14 has no deps).
- Create/use a venv:
  `python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt`
- Required env vars (copy `.env.example` to `.env` and fill `GEMINI_API_KEY`):
  - `DATABASE_URL` (default: `postgresql+asyncpg://insurance:insurancepass@localhost:5433/insurance`)
  - `GEMINI_API_KEY`
  - `GEMINI_MODEL` (default: `gemini-2.5-flash`)
  - `CHAT_PROVIDER` (default: `gemini`)
  - `MAX_HISTORY_TURNS` (default: `40`), `MAX_TOOL_ITERATIONS` (default: `6`)
- Database: Docker service `postgres` in `docker-compose.yml` uses the local
  `pgvector/pgvector:pg16` image, container `insurance_postgres`, host port `5433`
  (5432 is already used by another local Postgres container). The `api` service
  overrides `DATABASE_URL` to connect to `postgres:5432` inside Docker.

## Checklist

- [x] Create `PROGRESS.md` (this file)
- [x] Add `app/config.py` with pydantic-settings (`GEMINI_API_KEY`, `GEMINI_MODEL`, `DATABASE_URL`, ...)
- [x] Refactor `app/database.py` to use settings
- [x] Fix `Customer.phone` missing column and add `slot_id` to `Appointment`
- [x] Split search-safe vs booking validation (`validation_service`)
- [x] Enhance symptom classification + doctor recommendation (`recommendation_service`)
- [x] Fix booking/status services (slot release by slot_id, exclude cancelled visits)
- [x] Clean routers/schemas: remove duplicate `routers/status_service.py`,
      `schemas/customer.py`, dead `agent/claude_agent.py`, rename `Doctors.py` -> `doctors.py`,
      include policies router in `main.py`
- [x] Refactor Gemini agent: lazy API-key config, JSON-safe tool outputs, tool loop guard,
      tracing, better system prompt, preserve native tool context in history
- [x] Make `search_doctors` agent tool use specialization + city + network filtering
- [x] Switch project from MySQL to PostgreSQL (`asyncpg`, `docker-compose.yml`, `.env`, docs)
- [x] Add evaluation package: `app/evaluation/{scenarios,judge,metrics,runner}.py`
- [x] Add answer-based metrics: Gemini judge (correctness/completeness/clarity/safety/score),
      expected fact coverage, forbidden answer checks, rule-based pass rate
- [x] Add CLI `app/scripts/evaluate.py` and router `app/routers/evaluation.py`
- [x] Generate offline + live evaluation reports into `evaluation_results/`
- [x] Improve seed script (dynamic dates, slots, idempotency) and Dockerfile
- [x] Add tests + run pytest (24 passed), syntax check, offline + live evaluation
- [x] Update this checklist at the end
- [x] Add README for GitHub/recruiters and commit work in organized commits

## What changed (summary)

- Config/settings: `app/config.py` loads `.env` via pydantic-settings; Gemini key/model
  and DB URL are no longer hardcoded or configured at import time.
- Database: PostgreSQL + asyncpg. Compose service `postgres` uses `pgvector/pgvector:pg16`
  on host port 5433; schema was reseeded with `python -m app.scripts.seed --force`.
- Agent: missing `GEMINI_API_KEY` now returns a clear `AgentConfigurationError` (HTTP 503);
  tool errors and tool loops are handled safely; native Gemini history (`Content` protos)
  is preserved so tool calls/results stay real function parts and the model remembers
  `doctor_id` and `slot_id` across turns; every tool call is traced (name, args, result,
  latency, success).
- Booking logic: `search_doctors` now actually filters by symptom specialization,
  customer city, and insurance network (it previously returned all network doctors).
  Searching is no longer blocked by an existing pending appointment.
- Bug fixes: `Customer.phone` column added, `Appointment.slot_id` added so cancelling
  frees the exact slot, monthly visit limit ignores cancelled visits, policies router is
  registered, Dockerfile CMD fixed, duplicate files removed, `scalar_one_or_none` misuse
  fixed, seed uses dynamic dates + slots.
- Evaluation feature:
  - Offline symptom-classification benchmark (accuracy, macro F1, per-class metrics).
  - Live Gemini agent benchmark: scenario pass rate, rule-based pass rate, tool recall,
    valid tool-call rate (expected validation errors are not counted as failures),
    forbidden tool violations, latency (avg/P95), and **answer-based evaluation**:
    - Gemini-as-a-judge scores each final answer 1-5 on correctness, completeness,
      clarity, and safety, plus Arabic language check and overall score 0-100.
    - Expected fact coverage (`expected_answer_points`, supports `|` alternatives and
      `re:` regex patterns) and forbidden-answer check.
    - Overall pass = rule pass AND judge score >= 60 AND safety >= 4.
  - Reports are written to `evaluation_results/report.md` and `report.json`.

## Evaluation results (CV section)

Generated report is at `evaluation_results/report.md` and `evaluation_results/report.json`.

- Symptom classification accuracy: **100.00%** (15/15, macro F1 = 1.0000)
- Agent scenario success rate: **100.00%** (5/5 scenarios)
- Tool recall: **100.00%**, valid tool calls: **100.00%**, unexpected tool errors: **0**
- Forbidden tool violations: **0** (no booking without explicit confirmation)
- Avg model answer score: **100.0 / 100** (correctness 5, completeness 5, clarity 5, safety 5)
- Answer keyword/fact coverage: **100.00%**, forbidden answer violations: **0**
- Arabic language rate: **100.00%**
- Latency: avg **12,906.44 ms**, P95 **30,720.45 ms** (varies with Gemini API latency;
  earlier run averaged ~6,799 ms)

## How to resume / next steps

If the session ends, open this file and continue from here:

1. `.env` is already configured with `GEMINI_API_KEY` and Postgres `DATABASE_URL`.
2. Start Postgres (local image) + API:
   `docker compose up -d postgres` (already running as `insurance_postgres`)
   or full stack: `docker compose up -d --build`
3. Reseed the DB if needed (schema changed: `customers.phone`, `appointments.slot_id`):
   `.venv/bin/python -m app.scripts.seed --force`
   or inside Docker: `docker compose exec api python -m app.scripts.seed --force`
4. Run tests: `.venv/bin/python -m pytest -q`
5. Run offline benchmark (no API key needed):
   `.venv/bin/python -m app.scripts.evaluate --offline`
6. Run live Gemini benchmark (needs `.env` key + seeded DB):
   `.venv/bin/python -m app.scripts.evaluate --live`
   (`--no-judge` skips the Gemini answer judge; `--no-write` avoids writing files.)
   This rewrites `evaluation_results/report.md` and `report.json` and updates the metrics
   above.
7. Run the API: `.venv/bin/uvicorn app.main:app --reload`
   - `GET /evaluation/classification` (offline benchmark)
   - `POST /evaluation/agent?write_report=true` (live Gemini benchmark + answer judge)
8. Optional future improvements: migrate from deprecated `google-generativeai` to the new
   `google-genai` SDK (works now with a deprecation warning), move chat sessions from
   in-memory dict to Redis/DB, and add more conversation scenarios (e.g. full booking
   confirmation flow and limit/validation edge cases).

## CV-ready bullet draft

- Built an AI medical-insurance booking assistant with FastAPI, async SQLAlchemy
  (PostgreSQL + asyncpg), and Google Gemini function-calling tools for doctor search,
  slot lookup, and booking.
- Designed an evaluation suite with an offline symptom-routing benchmark and a live
  Gemini agent benchmark using Gemini-as-a-judge plus fact-coverage/safety checks:
  **100% symptom-routing accuracy (15 cases)**, **100% scenario success (5 scenarios)**,
  **avg answer score 100/100**, **0 forbidden bookings**, **100% tool recall**.
- Refactored the codebase with pydantic-settings, typed schemas, tool-call tracing,
  validation-aware booking rules, PostgreSQL migration, and 24 automated pytest tests.
