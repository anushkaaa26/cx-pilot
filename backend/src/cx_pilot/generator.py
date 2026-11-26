import os
import httpx
from cx_pilot.schemas import Citation


async def generate_cited_draft(
    subject: str,
    sanitized_body: str,
    category: str,
    escalate: bool,
    citations: list[Citation],
) -> str:
    api_key = os.getenv("LLM_API_KEY", "").strip()
    base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")

    sources_block = "\n".join(
        f"[{c.doc_id}] {c.title}: {c.snippet}" for c in citations
    ) or "No matching KB article retrieved."

    if api_key:
        prompt = (
            f"You are a customer support copilot for category '{category}'. "
            f"Escalation required: {escalate}.\n"
            f"Draft a concise, empathetic support reply grounded ONLY in the KB sources below. "
            f"Cite doc IDs inline like [KB-102]. If escalation is required, note that a specialist "
            f"is reviewing the case.\n\n"
            f"Subject: {subject}\nTicket: {sanitized_body}\n\nKB Sources:\n{sources_block}"
        )
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.post(
                    f"{base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={
                        "model": model,
                        "temperature": 0.2,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                content = data["choices"][0]["message"]["content"].strip()
                if content:
                    return content
        except Exception:
            pass

    top_cite = f"[{citations[0].doc_id}]" if citations else "[KB-GENERAL]"
    if escalate:
        return (
            f"Thank you for flagging '{subject}'. Because this request involves heightened risk or "
            f"account sensitivity ({category}), I have routed your ticket to a human specialist for "
            f"priority review while referencing {top_cite}."
        )
    return (
        f"Regarding '{subject}' ({category}): based on our policy in {top_cite}, "
        f"{citations[0].snippet if citations else 'our support team is reviewing your request and will update you shortly.'}"
    )
