# CX-Pilot — AI Support Triage & Cited Response Copilot
 
[![Live Demo](https://img.shields.io/badge/demo-live-brightgreen)](https://cx-pilot-me54.vercel.app/)
![Python](https://img.shields.io/badge/python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688)
![Next.js](https://img.shields.io/badge/Next.js-16-black)
![License](https://img.shields.io/badge/license-MIT-lightgrey)
 
**Live Frontend:** https://cx-pilot-me54.vercel.app/
**Repository:** https://github.com/anushkaaa26/cx-pilot
 
CX-Pilot is a customer support triage and response-drafting system built for **Kapture CX** workflows. It redacts sensitive customer PII before anything else touches the ticket, classifies intent and sentiment, computes an escalation risk score, retrieves grounded knowledge-base (KB) citations with hybrid BM25 + vector search, and drafts a cited reply. A dark-mode Next.js dashboard lets agents inspect each result and monitor resolution and escalation KPIs.
 
---
 
## Table of Contents
 
1. [Why CX-Pilot](#why-cx-pilot)
2. [Key Capabilities](#key-capabilities)
3. [Architecture](#architecture)
4. [Tech Stack](#tech-stack)
5. [Project Structure](#project-structure)
6. [Getting Started](#getting-started)
7. [Configuration](#configuration)
8. [API Reference](#api-reference)
9. [Testing](#testing)
10. [Deployment](#deployment)
11. [Design Decisions](#design-decisions)
12. [Limitations & Roadmap](#limitations--roadmap)
13. [Contributing](#contributing)
14. [License](#license)
---
 
## Why CX-Pilot
 
Support teams lose time on three repetitive steps: working out what a ticket is about, deciding whether it needs a human right now, and finding the right KB article to answer it. CX-Pilot automates those steps while keeping two safeguards in place:
 
- **Privacy first:** PII is masked *before* routing, retrieval, and drafting.
- **Grounded answers:** every draft reply cites the KB articles it was built from, so agents can verify before sending.
---
 
## Key Capabilities
 
| Capability | Module | What it does |
|---|---|---|
| **PII Redaction** | `privacy.py` | Uses Microsoft Presidio (`presidio-analyzer` + `presidio-anonymizer`) with spaCy `en_core_web_lg` to mask emails, phone numbers, credit cards, names, and Indian identity fields. |
| **Routing, Sentiment & Risk** | `router.py` | Classifies tickets into `billing_refund`, `account_security`, `technical_outage`, `shipping_fulfillment`, or `general_inquiry`; scores sentiment and risk (`0.0–1.0`); flags high-risk or sensitive enterprise/VIP tickets for human escalation. |
| **Hybrid Retrieval** | `retriever.py` | Combines lexical `BM25Okapi` scoring with vector similarity in `QdrantClient` (collection `cx_kb`) and returns top KB citations (`doc_id`, `title`, `snippet`, `score`). |
| **Cited Draft Generation** | `generator.py` | Produces a grounded reply that cites the retrieved articles. Falls back to a deterministic offline mode when `LLM_API_KEY` is not set. |
| **Triage Workbench & KPI Dashboard** | `frontend/src/app/page.tsx` | Submit tickets, inspect redacted text and citations, and track auto-resolution rate, escalation rate, triaged volume, and average latency. |
 
---
 
## Architecture
 
```mermaid
flowchart LR
    A[Ticket submitted<br/>POST /triage] --> B[PII Redaction<br/>Presidio + spaCy]
    B --> C[Router<br/>category, sentiment, risk]
    B --> D[Hybrid Retriever<br/>BM25 + Qdrant]
    C --> E{Escalate?}
    D --> F[Draft Generator<br/>cited reply]
    C --> F
    E -->|high risk / VIP| G[Human escalation]
    E -->|otherwise| H[Auto-resolve candidate]
    F --> I[Response + metrics]
    G --> I
    H --> I
    I --> J[Next.js dashboard]
```
 
**Request flow**
 
1. The ticket arrives at `POST /triage`.
2. `privacy.py` redacts PII; all later stages operate on the redacted text only.
3. `router.py` assigns a category, sentiment, and risk score, and decides whether to escalate.
4. `retriever.py` fetches the top KB matches using BM25 and Qdrant vector search.
5. `generator.py` drafts a reply citing those articles.
6. The response and latency are recorded for `GET /metrics` and shown on the dashboard.
---
 
## Tech Stack
 
**Backend:** Python 3.12, FastAPI, Uvicorn, Pydantic, Microsoft Presidio, spaCy (`en_core_web_lg`), `rank_bm25` (`BM25Okapi`), Qdrant client, Pytest
 
**Frontend:** Next.js 16 (App Router), TypeScript, Tailwind CSS
 
**Hosting:** Vercel (frontend); FastAPI backend deployed separately and reached through `NEXT_PUBLIC_API_URL`
 
---
 
## Project Structure
 
```text
cx-pilot/
├── backend/
│   ├── pyproject.toml
│   ├── data/
│   │   └── kb_articles.json
│   ├── src/
│   │   └── cx_pilot/
│   │       ├── __init__.py
│   │       ├── main.py
│   │       ├── schemas.py
│   │       ├── privacy.py
│   │       ├── router.py
│   │       ├── retriever.py
│   │       └── generator.py
│   └── tests/
│       └── test_triage.py
└── frontend/
    ├── package.json
    ├── next.config.ts
    └── src/
        └── app/
            └── page.tsx
```
 
---
 
## Getting Started
 
### Prerequisites
 
- Python 3.12 (Conda recommended)
- Node.js 18+ and npm
- Git
### 1. Clone the repository
 
```bash
git clone https://github.com/anushkaaa26/cx-pilot.git
cd cx-pilot
```
 
### 2. Backend (FastAPI)
 
```bash
conda create -n cxpilot python=3.12 -y
conda activate cxpilot
cd backend
pip install -e ".[dev]"
python -m spacy download en_core_web_lg
```
 
Run the tests, then start the server on `http://127.0.0.1:8000`:
 
```bash
pytest -v
uvicorn cx_pilot.main:app --reload --port 8000
```
 
Interactive API docs are available at `http://127.0.0.1:8000/docs`.
 
### 3. Frontend (Next.js)
 
```bash
cd frontend
npm install
```
 
Create `frontend/.env.local`:
 
```bash
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```
 
Then run in development or production mode:
 
```bash
npm run dev                      # development
npm run build && npm run start -- -p 3000   # production
```
 
Open `http://localhost:3000`.
 
---
 
## Configuration
 
| Variable | Where | Required | Description |
|---|---|---|---|
| `NEXT_PUBLIC_API_URL` | Frontend (`.env.local` / Vercel env vars) | Yes | Base URL of the running FastAPI backend, e.g. `https://<your-backend-url>`. |
| `LLM_API_KEY` | Backend environment | No | Enables LLM-based draft generation. If unset, `generator.py` uses its deterministic offline fallback. |
 
---
 
## API Reference
 
### `GET /health`
 
Service health check.
 
```json
{ "status": "ok", "service": "cx-pilot" }
```
 
### `GET /metrics`
 
Returns aggregate triage statistics: total tickets triaged, auto-resolved count, escalated count, auto-resolution rate, escalation rate, and average latency in milliseconds.
 
### `POST /triage`
 
Accepts a ticket and returns the redacted text, category, sentiment, risk score, escalation decision, draft reply, KB citations, and latency.
 
**Request**
 
```json
{
  "ticket_id": "TCK-1001",
  "customer_tier": "enterprise",
  "subject": "Refund not received",
  "body": "Hi, I'm Rahul Verma (rahul@example.com). My refund for order #84213 hasn't arrived after 10 days.",
  "order_or_account_ref": "84213"
}
```
 
`order_or_account_ref` is optional.
 
**Response** *(illustrative shape; exact field names are defined in `schemas.py`)*
 
```json
{
  "ticket_id": "TCK-1001",
  "redacted_text": "Hi, I'm <PERSON> (<EMAIL_ADDRESS>). My refund for order #84213 hasn't arrived after 10 days.",
  "category": "billing_refund",
  "sentiment": -0.4,
  "risk_score": 0.72,
  "escalate": true,
  "escalation_reason": "Enterprise customer with high-risk billing issue",
  "draft_reply": "Thanks for reaching out. Refunds are typically processed within ... [KB-102]",
  "citations": [
    {
      "doc_id": "KB-102",
      "title": "Refund processing timelines",
      "snippet": "Refunds are issued to the original payment method within ...",
      "score": 0.87
    }
  ],
  "latency_ms": 143
}
```
 
---
 
## Testing
 
```bash
cd backend
pytest -v
```
 
`tests/test_triage.py` covers the triage pipeline end to end: redaction, routing and escalation, retrieval, and draft generation.
 
---
 
## Deployment
 
**Frontend (Vercel)**
 
1. Import the repository into Vercel and set the root directory to `frontend`.
2. Add `NEXT_PUBLIC_API_URL` under *Project Settings → Environment Variables*, pointing to your hosted backend.
3. Deploy. Redeploy after changing the variable, since `NEXT_PUBLIC_*` values are inlined at build time.
**Backend**
 
Host the FastAPI app on any Python-capable platform (Render, Railway, Fly.io, a VM, or a container). Install dependencies, download the spaCy model during build, and start with:
 
```bash
uvicorn cx_pilot.main:app --host 0.0.0.0 --port $PORT
```
 
Make sure the backend allows CORS requests from your Vercel domain.
 
---
 
## Design Decisions
 
- **Redact before everything else.** Routing, retrieval, and generation never see raw PII, which limits exposure if any downstream component logs or calls an external LLM.
- **Hybrid retrieval.** BM25 handles exact terms (error codes, product names); vector search handles paraphrases. Combining them is more robust than either alone.
- **Offline fallback.** Deterministic drafting without `LLM_API_KEY` keeps the demo and tests reproducible and free to run.
- **Human in the loop.** High-risk and VIP tickets are escalated rather than auto-resolved, and every draft carries citations so agents can verify it.
---
 
## Limitations & Roadmap
 
**Current limitations**
 
- The KB is a small static file (`data/kb_articles.json`).
- Metrics are aggregated for the running process and are not persisted across restarts.
- Classification and risk scoring are rule/heuristic based and have not been benchmarked on large real-world ticket sets.
**Possible next steps**
 
- [ ] Persistent metrics storage (e.g. Postgres)
- [ ] KB ingestion pipeline and admin UI
- [ ] Evaluation harness for routing accuracy and citation relevance
- [ ] Authentication and per-tenant data isolation
- [ ] Multilingual PII redaction and drafting
---
 
## Contributing
 
1. Fork the repo and create a feature branch.
2. Make your changes and add tests under `backend/tests/`.
3. Run `pytest -v` and `npm run build`.
4. Open a pull request describing the change.
---
 
## License
 
Released under the MIT License. Add a `LICENSE` file to the repository root if one is not already present.
 
---
 
## Author
 
**Anushka Dhiman** — [@anushkaaa26](https://github.com/anushkaaa26)
 
