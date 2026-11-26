from pydantic import BaseModel, Field


class TicketInput(BaseModel):
    ticket_id: str = Field(..., min_length=1)
    customer_tier: str = Field(default="standard")
    subject: str = Field(..., min_length=1)
    body: str = Field(..., min_length=1)
    order_or_account_ref: str | None = None


class Citation(BaseModel):
    doc_id: str
    title: str
    snippet: str
    score: float


class TriageResponse(BaseModel):
    ticket_id: str
    sanitized_body: str
    category: str
    sentiment: str
    sentiment_score: float
    risk_score: float
    escalate_to_human: bool
    escalation_reason: str | None = None
    draft_reply: str
    citations: list[Citation]
    latency_ms: float


class MetricsSummary(BaseModel):
    total_triaged: int
    auto_resolved_count: int
    escalated_count: int
    auto_resolution_rate: float
    escalation_rate: float
    avg_latency_ms: float
