from pathlib import Path
import time
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from cx_pilot.generator import generate_cited_draft
from cx_pilot.privacy import PIIRedactor
from cx_pilot.retriever import HybridKBRetriever
from cx_pilot.router import classify_ticket
from cx_pilot.schemas import MetricsSummary, TicketInput, TriageResponse

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
KB_PATH = DATA_DIR / "kb_articles.json"

app = FastAPI(title="CX-Pilot API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

redactor = PIIRedactor()
retriever = HybridKBRetriever(KB_PATH)

_stats = {
    "total_triaged": 0,
    "auto_resolved_count": 0,
    "escalated_count": 0,
    "total_latency_ms": 0.0,
}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "cx-pilot"}


@app.get("/metrics", response_model=MetricsSummary)
def get_metrics() -> MetricsSummary:
    total = _stats["total_triaged"]
    escalated = _stats["escalated_count"]
    resolved = _stats["auto_resolved_count"]
    return MetricsSummary(
        total_triaged=total,
        auto_resolved_count=resolved,
        escalated_count=escalated,
        auto_resolution_rate=round((resolved / total) * 100, 1) if total else 0.0,
        escalation_rate=round((escalated / total) * 100, 1) if total else 0.0,
        avg_latency_ms=round(_stats["total_latency_ms"] / total, 2) if total else 0.0,
    )


@app.post("/triage", response_model=TriageResponse)
async def triage_ticket(payload: TicketInput) -> TriageResponse:
    t0 = time.perf_counter()

    sanitized_body = redactor.redact(payload.body)
    signals = classify_ticket(payload.subject, sanitized_body, payload.customer_tier)
    citations = retriever.search(f"{payload.subject} {sanitized_body}", top_k=3)
    draft_reply = await generate_cited_draft(
        subject=payload.subject,
        sanitized_body=sanitized_body,
        category=signals.category,
        escalate=signals.escalate_to_human,
        citations=citations,
    )

    latency_ms = round((time.perf_counter() - t0) * 1000, 2)
    _stats["total_triaged"] += 1
    _stats["total_latency_ms"] += latency_ms
    if signals.escalate_to_human:
        _stats["escalated_count"] += 1
    else:
        _stats["auto_resolved_count"] += 1

    return TriageResponse(
        ticket_id=payload.ticket_id,
        sanitized_body=sanitized_body,
        category=signals.category,
        sentiment=signals.sentiment,
        sentiment_score=signals.sentiment_score,
        risk_score=signals.risk_score,
        escalate_to_human=signals.escalate_to_human,
        escalation_reason=signals.escalation_reason,
        draft_reply=draft_reply,
        citations=citations,
        latency_ms=latency_ms,
    )
