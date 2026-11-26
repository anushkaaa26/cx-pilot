from fastapi.testclient import TestClient
from cx_pilot.main import app

client = TestClient(app)


def test_health() -> None:
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_pii_redaction_and_normal_triage() -> None:
    res = client.post(
        "/triage",
        json={
            "ticket_id": "TCK-101",
            "customer_tier": "standard",
            "subject": "Webhook 500 timeout",
            "body": "Our endpoint returned 500 errors. Contact me at user@example.com or +91-9876543210.",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["category"] == "technical_outage"
    assert "user@example.com" not in data["sanitized_body"]
    assert "<EMAIL_ADDRESS>" in data["sanitized_body"]
    assert data["escalate_to_human"] is False
    assert len(data["citations"]) >= 1


def test_high_risk_escalation() -> None:
    res = client.post(
        "/triage",
        json={
            "ticket_id": "TCK-102",
            "customer_tier": "enterprise",
            "subject": "Unauthorized chargeback and fraud alert",
            "body": "We see unauthorized duplicate charge and fraud on our enterprise billing account.",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["escalate_to_human"] is True
    assert data["risk_score"] >= 0.65
    assert data["escalation_reason"] is not None
