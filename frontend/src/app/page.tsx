"use client";

import { useEffect, useState } from "react";

interface Citation {
  doc_id: string;
  title: string;
  snippet: string;
  score: number;
}

interface TriageResult {
  ticket_id: string;
  sanitized_body: string;
  category: string;
  sentiment: string;
  sentiment_score: number;
  risk_score: number;
  escalate_to_human: boolean;
  escalation_reason: string | null;
  draft_reply: string;
  citations: Citation[];
  latency_ms: number;
}

interface Metrics {
  total_triaged: number;
  auto_resolved_count: number;
  escalated_count: number;
  auto_resolution_rate: number;
  escalation_rate: number;
  avg_latency_ms: number;
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export default function HomePage() {
  const [ticketId, setTicketId] = useState("TCK-201");
  const [customerTier, setCustomerTier] = useState("standard");
  const [subject, setSubject] = useState("Duplicate payment and refund status");
  const [body, setBody] = useState(
    "I was charged twice on my card. Reach me at priya@example.com for order #9921."
  );
  const [result, setResult] = useState<TriageResult | null>(null);
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [loading, setLoading] = useState(false);

  async function loadMetrics() {
    try {
      const res = await fetch(`${API_BASE}/metrics`, { cache: "no-store" });
      if (res.ok) {
        setMetrics(await res.json());
      }
    } catch {
      // Backend may not be running yet
    }
  }

  useEffect(() => {
    loadMetrics();
  }, []);

  async function handleTriage(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/triage`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ticket_id: ticketId,
          customer_tier: customerTier,
          subject,
          body,
        }),
      });
      if (res.ok) {
        const data: TriageResult = await res.json();
        setResult(data);
        await loadMetrics();
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen bg-neutral-950 text-neutral-100 p-6 md:p-10">
      <div className="max-w-5xl mx-auto space-y-8">
        <header className="flex flex-col md:flex-row md:items-center md:justify-between border-b border-neutral-800 pb-5">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight">CX-Pilot Support Triage</h1>
            <p className="text-sm text-neutral-400">
              PII redaction, category & sentiment routing, hybrid BM25 + Qdrant citations, and risk escalation
            </p>
          </div>
          <span className="mt-2 md:mt-0 inline-block rounded border border-neutral-800 bg-neutral-900 px-3 py-1 text-xs text-neutral-300">
            FastAPI · Presidio · Qdrant/BM25
          </span>
        </header>

        <section className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="rounded-lg border border-neutral-800 bg-neutral-900 p-4">
            <p className="text-xs text-neutral-400">Auto-Resolution Rate</p>
            <p className="text-2xl font-semibold mt-1">{metrics ? `${metrics.auto_resolution_rate}%` : "0.0%"}</p>
          </div>
          <div className="rounded-lg border border-neutral-800 bg-neutral-900 p-4">
            <p className="text-xs text-neutral-400">Escalation Rate</p>
            <p className="text-2xl font-semibold mt-1">{metrics ? `${metrics.escalation_rate}%` : "0.0%"}</p>
          </div>
          <div className="rounded-lg border border-neutral-800 bg-neutral-900 p-4">
            <p className="text-xs text-neutral-400">Tickets Triaged</p>
            <p className="text-2xl font-semibold mt-1">{metrics ? metrics.total_triaged : 0}</p>
          </div>
          <div className="rounded-lg border border-neutral-800 bg-neutral-900 p-4">
            <p className="text-xs text-neutral-400">Avg Latency</p>
            <p className="text-2xl font-semibold mt-1">{metrics ? `${metrics.avg_latency_ms} ms` : "0 ms"}</p>
          </div>
        </section>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <form onSubmit={handleTriage} className="rounded-lg border border-neutral-800 bg-neutral-900 p-5 space-y-4">
            <h2 className="text-sm font-medium uppercase tracking-wider text-neutral-400">Incoming Ticket</h2>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs text-neutral-400 mb-1">Ticket ID</label>
                <input
                  value={ticketId}
                  onChange={(e) => setTicketId(e.target.value)}
                  className="w-full rounded border border-neutral-700 bg-neutral-950 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs text-neutral-400 mb-1">Customer Tier</label>
                <select
                  value={customerTier}
                  onChange={(e) => setCustomerTier(e.target.value)}
                  className="w-full rounded border border-neutral-700 bg-neutral-950 px-3 py-2 text-sm"
                >
                  <option value="standard">standard</option>
                  <option value="enterprise">enterprise</option>
                  <option value="vip">vip</option>
                </select>
              </div>
            </div>
            <div>
              <label className="block text-xs text-neutral-400 mb-1">Subject</label>
              <input
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                className="w-full rounded border border-neutral-700 bg-neutral-950 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-neutral-400 mb-1">Message Body</label>
              <textarea
                rows={4}
                value={body}
                onChange={(e) => setBody(e.target.value)}
                className="w-full rounded border border-neutral-700 bg-neutral-950 px-3 py-2 text-sm"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full rounded bg-neutral-100 text-neutral-950 font-medium py-2 text-sm hover:bg-white disabled:opacity-50"
            >
              {loading ? "Triaging..." : "Run Triage"}
            </button>
          </form>

          <div className="rounded-lg border border-neutral-800 bg-neutral-900 p-5 space-y-4">
            <h2 className="text-sm font-medium uppercase tracking-wider text-neutral-400">Triage Output</h2>
            {!result ? (
              <p className="text-sm text-neutral-500">Submit a ticket to inspect PII redaction, routing, and KB citations.</p>
            ) : (
              <div className="space-y-3 text-sm">
                <div className="flex flex-wrap gap-2">
                  <span className="rounded bg-neutral-800 px-2.5 py-1 text-xs">Category: {result.category}</span>
                  <span className="rounded bg-neutral-800 px-2.5 py-1 text-xs">
                    Sentiment: {result.sentiment} ({result.sentiment_score})
                  </span>
                  <span className="rounded bg-neutral-800 px-2.5 py-1 text-xs">Risk: {result.risk_score}</span>
                  <span
                    className={`rounded px-2.5 py-1 text-xs font-medium ${
                      result.escalate_to_human
                        ? "bg-red-950 text-red-300 border border-red-800"
                        : "bg-emerald-950 text-emerald-300 border border-emerald-800"
                    }`}
                  >
                    {result.escalate_to_human ? "ESCALATE TO HUMAN" : "AUTO-RESOLVED DRAFT"}
                  </span>
                </div>
                {result.escalation_reason && (
                  <p className="text-xs text-red-300">Reason: {result.escalation_reason}</p>
                )}
                <div>
                  <p className="text-xs text-neutral-400">Sanitized Body (PII Redacted)</p>
                  <p className="rounded bg-neutral-950 border border-neutral-800 p-2.5 mt-1 text-neutral-200">
                    {result.sanitized_body}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-neutral-400">Draft Reply</p>
                  <p className="rounded bg-neutral-950 border border-neutral-800 p-2.5 mt-1 text-neutral-200">
                    {result.draft_reply}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-neutral-400">KB Citations</p>
                  <ul className="mt-1 space-y-1.5">
                    {result.citations.map((c) => (
                      <li key={c.doc_id} className="rounded bg-neutral-950 border border-neutral-800 p-2 text-xs">
                        <span className="font-semibold text-neutral-200">[{c.doc_id}] {c.title}</span>{" "}
                        <span className="text-neutral-400">(score: {c.score})</span>
                        <p className="text-neutral-400 mt-0.5">{c.snippet}</p>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </main>
  );
}
