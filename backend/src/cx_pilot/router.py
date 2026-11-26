from dataclasses import dataclass


@dataclass
class TriageSignals:
    category: str
    sentiment: str
    sentiment_score: float
    risk_score: float
    escalate_to_human: bool
    escalation_reason: str | None


NEGATIVE_TOKENS = {
    "angry", "unacceptable", "charged twice", "fraud", "scam", "lawyer",
    "legal", "refund missing", "broken", "failed", "down", "urgent", "cancel",
}
HIGH_RISK_TOKENS = {
    "chargeback", "fraud", "unauthorized", "legal", "lawyer", "breach",
    "data leak", "duplicate charge", "outage", "regulatory",
}
CATEGORY_RULES: list[tuple[str, set[str]]] = [
    ("billing_refund", {"refund", "invoice", "charged", "billing", "payment", "double"}),
    ("account_security", {"login", "password", "2fa", "otp", "unauthorized", "locked", "fraud"}),
    ("technical_outage", {"error", "500", "timeout", "webhook", "api", "down", "bug", "crash"}),
    ("shipping_fulfillment", {"delivery", "shipped", "tracking", "late", "package", "address"}),
]


def classify_ticket(subject: str, body: str, customer_tier: str) -> TriageSignals:
    combined = f"{subject} {body}".lower()

    category = "general_inquiry"
    best_hits = 0
    for cat_name, keywords in CATEGORY_RULES:
        hits = sum(1 for kw in keywords if kw in combined)
        if hits > best_hits:
            best_hits = hits
            category = cat_name

    neg_hits = sum(1 for tok in NEGATIVE_TOKENS if tok in combined)
    sentiment_score = round(max(-1.0, min(1.0, 0.35 - 0.28 * neg_hits)), 2)
    if sentiment_score <= -0.25:
        sentiment = "negative"
    elif sentiment_score >= 0.25:
        sentiment = "positive"
    else:
        sentiment = "neutral"

    risk_hits = sum(1 for tok in HIGH_RISK_TOKENS if tok in combined)
    tier_boost = 0.20 if customer_tier.lower() in {"enterprise", "vip"} else 0.0
    risk_score = round(
        min(1.0, 0.12 + 0.28 * risk_hits + 0.12 * max(0, neg_hits - 1) + tier_boost),
        2,
    )

    reasons: list[str] = []
    if risk_score >= 0.65:
        reasons.append(f"high risk score ({risk_score:.2f})")
    if sentiment == "negative" and customer_tier.lower() in {"enterprise", "vip"}:
        reasons.append(f"negative sentiment on {customer_tier} account")
    if any(tok in combined for tok in {"fraud", "chargeback", "legal", "lawyer", "unauthorized"}):
        reasons.append("sensitive billing/legal/security trigger")

    escalate = len(reasons) > 0
    return TriageSignals(
        category=category,
        sentiment=sentiment,
        sentiment_score=sentiment_score,
        risk_score=risk_score,
        escalate_to_human=escalate,
        escalation_reason="; ".join(reasons) if reasons else None,
    )
