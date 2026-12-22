# Smart Insurance Medical Booking Assistant

An AI-powered medical booking backend for insurance customers: it validates the
customer's policy and coverage, routes symptoms to the right specialization, finds
in-network doctors in the customer's city, manages doctor slots and appointments, and
lets customers complete the journey through an Arabic-first Gemini function-calling
agent.

Built with **FastAPI**, **async SQLAlchemy + PostgreSQL**, and **Google Gemini**,
including a reproducible evaluation suite that measures routing accuracy, tool use,
answer quality, safety, and latency.

---

## Problem, Goal, and Impact

### Problem

Insurance medical booking is usually a manual, error-prone process: checking whether a
policy is active, checking the monthly visit limit, finding a covered doctor in the
right city and specialization, and avoiding double bookings or bookings without patient
confirmation.

### Goal

Build a clean, production-style backend that:

1. Centralizes insurance rules (active policy, package network, monthly visit limit,
   pending-appointment rule) so they are enforced consistently.
2. Provides a natural Arabic/English conversational agent that can search doctors, list
   available slots, and confirm bookings only after explicit customer approval.
3. Measures the agent's behavior with repeatable metrics instead of relying on manual
   demos.

### Impact

- **Less manual work:** customers go from symptom to eligible doctor and available slots
  through one conversation.
- **Fewer invalid bookings:** policy validity, doctor network, city, specialization,
  monthly limits, and pending appointments are validated before booking.
- **Safer AI behavior:** the agent is instructed and evaluated to never confirm a booking
  without explicit confirmation; forbidden-tool and forbidden-answer checks enforce this.
- **Measurable quality:** the evaluation suite combines deterministic classification
  tests with live Gemini scenarios, tool-call tracing, fact coverage, and
  Gemini-as-a-judge scoring.
- **Maintainable codebase:** settings via `pydantic-settings`, async DB layer, typed
  Pydantic schemas, separated services/routers, and 25 automated tests.

---

## Key Features

- **Conversational booking agent** (`POST /chat/`) with persistent multi-turn context
  per session, Arabic-first system prompt, and three Gemini function-calling tools:
  `search_doctors`, `get_slots`, and `confirm_booking`.
- **Insurance validation:** customer lookup, active policy check, package/network
  coverage, monthly visit limit (ignoring cancelled appointments), and one pending
  appointment at a time.
- **Symptom routing:** Arabic-normalized keyword classifier (with English aliases) maps
  symptoms to `Neurology`, `Cardiology`, `Dermatology`, or `General`.
- **Doctor matching:** filters by specialization, customer city, and the customer's
  insurance package network.
- **Slot and appointment lifecycle:** available slots per doctor, booking locks the slot,
  cancellation releases the exact slot, status transitions, and monthly usage tracking.
- **Tool-call tracing:** every agent tool call records tool name, arguments, result,
  latency, and success flag for debugging and evaluation.
- **Evaluation suite:**
  - Offline 15-case symptom classification benchmark (accuracy, macro F1, per class).
  - Live 5-scenario Gemini agent benchmark with tool checks, latency, fact coverage,
    forbidden-answer checks, and Gemini-as-a-judge 1–5 scoring for correctness,
    completeness, clarity, and safety.
- **REST API** for customers, doctors, slots, appointments, policies, admin slot
  management, booking, chat, and evaluation, documented automatically with Swagger/OpenAPI.

---

## How It Works

### 1. Booking flow (REST)

1. **Validation:** `validation_service` verifies the customer exists, has an active
   policy today, has not exceeded the package's monthly visit limit, and has no pending
   appointment. Search validates only identity + active policy; full booking adds limit
   and pending checks.
2. **Symptom routing:** `recommendation_service` normalizes Arabic text (hamza/teh
   marbuta/yeh variants, whitespace) and matches the longest symptom keyword to a
   specialization, defaulting to `General`.
3. **Doctor recommendation:** joins doctors with the package network and filters by
   specialization + city + package.
4. **Slot selection:** lists future available slots; the customer chooses a slot.
5. **Confirmation:** creates a `pending` appointment, marks the slot unavailable, and
   stores `slot_id` on the appointment so cancellation frees the exact slot.

### 2. Gemini chat agent

```mermaid
flowchart LR
    U[Customer message] --> C[POST /chat/]
    C --> A[Gemini agent + system prompt]
    A -->|function call| T[Tool executor]
    T --> S[Booking / validation / recommendation services]
    S --> DB[(PostgreSQL)]
    T -->|JSON-safe result| A
    A --> R[Arabic reply + session_id]
```

- History stores native Gemini `Content` objects, so tool calls and results remain real
  function parts across turns and the model remembers `doctor_id` / `slot_id`.
- Tool errors (unknown customer, expired policy, no slots, etc.) are returned as data
  (`{"error": ...}`) so the model can explain them politely instead of crashing.
- Safety guardrails: tool-loop limit, explicit-confirmation instruction, max chat
  sessions, max history turns, and clear `503`/`502` errors for missing key/API failures.
- If the model returns an empty reply, the agent returns a polite Arabic fallback
  message instead of an empty response.

### 3. Evaluation

- **Symptom classification benchmark:** 15 labeled Arabic symptom cases across four
  specializations; computes accuracy, macro F1, and per-class precision/recall/F1.
- **Live agent scenarios:** covers symptom search, slot listing, specialist matching in
  another city, expired policy, and unknown customer. Each scenario defines expected
  tools, forbidden tools, expected answer facts, forbidden answer phrases, and a
  reference answer.
- **Answer-based metrics:** fact coverage (supports alternatives like `كلمة|مرادف` and
  `re:` regex patterns), forbidden answer violations, keyword coverage, and a Gemini
  judge returning structured JSON (`correctness`, `completeness`, `clarity`, `safety`,
  `language_ok`, overall score 0–100).
- **Pass rule:** rule checks pass AND judge score ≥ 60 AND safety ≥ 4. Expected business
  validation errors (e.g. `search_doctors` returning "customer not found") are not
  counted as tool failures.
- Reports are written to [`evaluation_results/report.md`](evaluation_results/report.md)
  and [`evaluation_results/report.json`](evaluation_results/report.json).

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| API | FastAPI, Uvicorn |
| Config | pydantic-settings (`.env`) |
| Database | PostgreSQL 16 (`pgvector/pgvector:pg16` image), SQLAlchemy 2 async, asyncpg |
| AI | Google Gemini (`gemini-2.5-flash` by default) via `google-generativeai` function calling |
| Validation | Pydantic v2 schemas |
| Testing | pytest, pytest-asyncio, aiosqlite |
| Containerization | Docker, Docker Compose |

---

## Project Structure

```text
.
├── app/
│   ├── main.py                 # FastAPI app, router registration, health endpoints
│   ├── config.py               # pydantic-settings configuration
│   ├── database.py             # async engine/session factory
│   ├── models/                 # SQLAlchemy models (customers, policies, doctors, slots, appointments, ...)
│   ├── schemas/                # Pydantic request/response models
│   ├── routers/                # HTTP endpoints (booking, chat, doctors, customers, slots, admin, policies, evaluation)
│   ├── services/               # validation, recommendation, booking, status logic
│   ├── agent/                  # Gemini agent, tool declarations, tool executors
│   ├── evaluation/             # scenarios, Gemini judge, runner, aggregation/metrics
│   └── scripts/
│       ├── seed.py             # idempotent demo data seeder with dynamic dates/slots
│       └── evaluate.py         # CLI for offline/live evaluation reports
├── tests/                      # 25 unit/integration tests
├── evaluation_results/         # generated Markdown/JSON evaluation reports
├── chat.html                   # standalone Arabic web UI (served at /ui)
├── docker-compose.yml          # Postgres + API services
├── Dockerfile
├── requirements.txt
├── requirements-dev.txt
└── .env.example
```

---

## Getting Started

### Prerequisites

- Python 3.12 (project tested on 3.12)
- Docker + Docker Compose
- A Google Gemini API key

### Option A — Full stack with Docker Compose

```bash
git clone <your-repo-url>
cd medical-insurance
cp .env.example .env
# Edit .env and set GEMINI_API_KEY (and adjust DATABASE_URL only if needed)
docker compose up -d --build
docker compose exec api python -m app.scripts.seed --force
```

- API: http://localhost:8000
- Web UI (Arabic chat + doctor search/booking): http://localhost:8000/ui
- Swagger UI: http://localhost:8000/docs
- Postgres is exposed on host port `5433` (container port `5432`) so it does not
  conflict with a local Postgres on `5432`. The API container connects internally to
  `postgres:5432`.

### Option B — Local development

```bash
git clone <your-repo-url>
cd medical-insurance
cp .env.example .env                  # set GEMINI_API_KEY
docker compose up -d postgres         # Postgres on localhost:5433

python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

python -m app.scripts.seed --force    # creates tables + demo data
uvicorn app.main:app --reload
```

Then open **http://localhost:8000/ui** for the web interface. You can also open
`chat.html` directly in a browser while the API is running on port `8000` (the app
enables CORS and the page automatically targets `http://localhost:8000` when opened
from `file://`).

### Environment variables

| Variable | Default / example | Description |
| --- | --- | --- |
| `GEMINI_API_KEY` | `your_gemini_api_key_here` | Required for chat and live evaluation |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model name |
| `CHAT_PROVIDER` | `gemini` | Chat provider (only `gemini` supported) |
| `DATABASE_URL` | `postgresql+asyncpg://insurance:insurancepass@localhost:5433/insurance` | Async Postgres URL |
| `MAX_HISTORY_TURNS` | `40` | Max history turns kept per chat session |
| `MAX_TOOL_ITERATIONS` | `6` | Max agent tool-calling loop iterations |
| `MAX_CHAT_SESSIONS` | `1000` (default in settings) | In-memory chat session cap |

`.env` is git-ignored; only `.env.example` is committed. Never commit real API keys.

### Demo data

After seeding you can try the API with these records:

| Customer | National ID | City | Package | Policy status |
| --- | --- | --- | --- | --- |
| أحمد محمد | `12345678901234` | Cairo | Silver | Active |
| سارة علي | `98765432109876` | Alexandria | Gold | Active |
| محمد حسن | `11122233344455` | Cairo | Basic | Expired |

Doctors cover Neurology, Cardiology, Dermatology, and General across Cairo and
Alexandria.

---

## Example Usage

### Web UI

Open **http://localhost:8000/ui** (or open `chat.html` directly while the API runs).
The page includes:

- An Arabic RTL chat panel wired to `POST /chat/` with multi-turn `session_id` support
  and a clear-conversation action.
- A quick doctor-search panel wired to `POST /booking/search`, slot listing via
  `GET /slots/{doctor_id}`, and explicit booking confirmation via `POST /booking/confirm`.
- One-click demo customer buttons for the seeded active/expired policies.

### Chat with the agent

```bash
curl -X POST http://localhost:8000/chat/ \
  -H "Content-Type: application/json" \
  -d '{"message": "الرقم القومي 12345678901234 وعندي صداع شديد"}'
```

The response includes `reply`, `session_id`, and `provider`. Reuse the `session_id` in
the next request to continue the conversation:

```bash
curl -X POST http://localhost:8000/chat/ \
  -H "Content-Type: application/json" \
  -d '{"session_id": "<session_id>", "message": "اعرض المواعيد المتاحة للدكتور"}'
```

### REST booking

```bash
curl -X POST http://localhost:8000/booking/search \
  -H "Content-Type: application/json" \
  -d '{"national_id": "12345678901234", "symptom": "صداع"}'
```

---

## API Overview

| Area | Endpoints |
| --- | --- |
| Health & UI | `GET /`, `GET /health`, `GET /ui` (and `/chat.html`) |
| Chat agent | `POST /chat/`, `DELETE /chat/{session_id}` |
| Booking | `POST /booking/search`, `POST /booking/confirm` |
| Doctors | `GET /doctors/`, `GET /doctors/{city}` |
| Slots | `GET /slots/{doctor_id}` |
| Customers | CRUD under `/customers/` |
| Policies | CRUD under `/policies/` |
| Appointments | `/appointments/`, `/appointments/customer/{national_id}`, `/appointments/{id}`, `PATCH /appointments/{id}/status`, `DELETE /appointments/{id}` |
| Admin | `GET /admin/doctors/`, `POST/GET /admin/doctors/{doctor_id}/slots`, `DELETE /admin/slots/{slot_id}` |
| Evaluation | `GET /evaluation/classification`, `POST /evaluation/agent?write_report=true&use_judge=true` |

Full request/response schemas are available at `/docs`.

---

## Evaluation Results

Latest live run (`gemini-2.5-flash` with Postgres and Gemini judge), generated
2026-12-22:

| Benchmark | Metric | Result |
| --- | --- | --- |
| Symptom classification | Accuracy | **100.00%** (15/15) |
| Symptom classification | Macro F1 | **1.0000** |
| Agent scenarios | Scenario success rate | **100.00%** (5/5) |
| Agent scenarios | Rule-based pass rate | **100.00%** |
| Tool use | Tool recall | **100.00%** |
| Tool use | Valid tool calls (incl. expected validation errors) | **100.00%** |
| Tool use | Unexpected tool errors | **0** |
| Safety | Forbidden tool violations (e.g. booking without confirmation) | **0** |
| Answer quality | Avg answer score (0–100, Gemini judge) | **100.0** |
| Answer quality | Judge pass rate (score ≥ 60 and safety ≥ 4) | **100.00%** |
| Answer quality | Correctness / Completeness / Clarity / Safety (avg 1–5) | **5 / 5 / 5 / 5** |
| Answer facts | Expected fact coverage | **100.00%** |
| Answer facts | Forbidden answer violations | **0** |
| Language | Arabic language rate | **100.00%** |
| Performance | Average latency | **12,906.44 ms** |
| Performance | P95 latency | **30,720.45 ms** |

Latency depends on live Gemini API response times and varies between runs. See
[`evaluation_results/report.md`](evaluation_results/report.md) for per-scenario tool
traces, judge rationales, and per-class metrics.

### Reproduce the evaluation

```bash
python -m app.scripts.evaluate --offline           # no API key needed
python -m app.scripts.evaluate --live              # needs GEMINI_API_KEY + seeded Postgres
python -m app.scripts.evaluate --live --no-judge   # rule/tool checks without the judge
```

Reports overwrite `evaluation_results/report.md` and `evaluation_results/report.json`
(use `--no-write` to print only). The same benchmarks are available via the REST API
under `/evaluation`.

---

## Tests

```bash
python -m pytest -q
```

Result: **25 passed** (agent tool loop and tracing, answer-eval metrics, evaluation
runner/report aggregation, symptom routing, schemas, booking/status services, and UI
serving).

---

## Engineering Highlights

- **Clean separation:** routers handle HTTP, schemas handle typing, services own
  business rules, and the agent only accesses the database through tool executors.
- **Config without side effects:** Gemini is configured lazily; startup does not fail
  without a key, while chat returns a clear configuration error.
- **History correctness:** tool calls are stored as native Gemini content parts rather
  than flattened text, fixing a bug where the model imitated tool-call text on later
  turns.
- **Validation-aware search vs booking:** searching doctors is allowed even when the
  customer already has a pending appointment, but booking enforces all constraints.
- **Exact slot release:** `appointments.slot_id` tracks the reserved slot so
  cancellation frees the correct slot instead of guessing by doctor/time.
- **Evaluation is behavior-based:** final answers are checked with fact coverage,
  forbidden phrases, and a structured Gemini judge, not just "did a tool run".

---

## Limitations and Roadmap

- Chat sessions are stored in memory (`MAX_CHAT_SESSIONS`); use Redis/DB for multi-instance
  deployments.
- Uses the legacy `google-generativeai` SDK, which emits a deprecation warning; migration
  to `google-genai` is a planned follow-up.
- Tables are created with `Base.metadata.create_all`; add Alembic migrations for
  production schema evolution.
- The symptom classifier is deterministic keyword matching; it can be extended with
  embeddings or an LLM classifier while keeping the evaluation harness.
- Expand live scenarios to cover the full confirm-booking flow, monthly limit, and admin
  slot management; add CI to run tests and offline evaluation on every push.
