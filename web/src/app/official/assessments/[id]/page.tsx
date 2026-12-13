"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Navbar } from "@/components/Navbar";
import { ArrowLeft, CheckCircle2, AlertCircle, Tag, Clock } from "lucide-react";

const TAXONOMY_CATEGORIES = [
  "machinery_equipment",
  "raw_materials_inventory",
  "furniture_fixtures",
  "tools_accessories",
  "rent_utilities",
  "transportation_logistics",
  "repairs_maintenance",
  "marketing_services",
  "other_approved_expenses",
  "unknown_unclear",
];

export default function AssessmentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [user, setUser] = useState<{ userId: string; displayName: string; role: string } | null>(null);
  const [data, setData] = useState<Record<string, any> | null>(null);
  const [decision, setDecision] = useState("VERIFIED");
  const [reason, setReason] = useState("");
  const [confirmPending, setConfirmPending] = useState(false);
  const [msg, setMsg] = useState("");
  const [annStatus, setAnnStatus] = useState("");
  const [timeline, setTimeline] = useState<Array<Record<string, any>>>([]);

  async function loadTimeline(docId: string) {
    const tRes = await fetch(`/api/loantrack/v1/documents/${docId}/timeline`);
    if (tRes.ok) {
      const tData = await tRes.json();
      setTimeline(Array.isArray(tData?.events) ? tData.events : []);
    }
  }

  async function load() {
    const sRes = await fetch("/api/auth/session");
    if (!sRes.ok) {
      router.push("/");
      return;
    }
    const sData = await sRes.json();
    if (sData.user.role === "BENEFICIARY") {
      router.push("/beneficiary");
      return;
    }
    setUser(sData.user);

    const res = await fetch(`/api/loantrack/v1/assessments/${id}`);
    if (res.ok) {
      const loaded = await res.json();
      setData(loaded);
      if (loaded?.document_id) {
        await loadTimeline(loaded.document_id);
      }
    }
  }

  useEffect(() => {
    load();
  }, [id]);

  async function submitDecision() {
    setMsg("");
    const res = await fetch(`/api/loantrack/v1/assessments/${id}/review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        reviewer_id: user?.userId || "OFFICIAL",
        decision,
        reason,
      }),
    });
    if (res.ok) {
      const updated = await res.json();
      setData(updated);
      if (updated?.document_id) {
        await loadTimeline(updated.document_id);
      }
      setReason("");
      setConfirmPending(false);
      setMsg("Human decision recorded. Original machine assessment remains preserved.");
    } else {
      const err = await res.json().catch(() => ({}));
      setMsg(err.detail || err.error || "Failed to record decision.");
    }
  }

  async function sendToGoldQueue(idx: number) {
    if (!data) return;
    const item = data.extraction_results?.line_items?.[idx] || {};
    const cls = data.classification_results?.[idx] || {};
    const mat = data.purpose_matching_results?.[idx] || {};
    const res = await fetch("/api/loantrack/v1/annotations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        assessment_id: data.assessment_id,
        document_id: data.document_id,
        line_item_index: idx,
        purchase_description: item.description || "Unknown item",
        predicted_category: cls.predicted_category || "unknown_unclear",
        model_cls_confidence: cls.confidence ?? null,
        human_category: cls.predicted_category || "unknown_unclear",
        human_cls_status: "CONFIRMED",
        predicted_matching_status: mat.matching_status || "INSUFFICIENT_INFORMATION",
        human_matching_status: mat.matching_status || "INSUFFICIENT_INFORMATION",
        reviewer_comments: "Queued from official assessment review.",
        reviewer_id: user?.userId || "OFFICIAL",
        is_synthetic_demo: String(data.loan_id || "").startsWith("DEMO"),
      }),
    });
    if (res.ok) {
      setAnnStatus(`Line item #${idx + 1} added to Gold Annotation Queue.`);
    } else {
      setAnnStatus("Could not queue annotation.");
    }
  }

  if (!data) {
    return (
      <div className="min-h-screen bg-slate-50 flex flex-col">
        <Navbar user={user} />
        <div className="p-8 text-sm text-slate-600">Loading assessment {id}...</div>
      </div>
    );
  }

  const lineItems = data.extraction_results?.line_items || [];
  const clsList = data.classification_results || [];
  const matchList = data.purpose_matching_results || [];

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      <Navbar user={user} />
      <main className="max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Link href="/official" className="inline-flex items-center gap-1 text-xs text-slate-600 hover:text-slate-900">
              <ArrowLeft className="w-4 h-4" aria-hidden="true" /> Back to Queue
            </Link>
            <h1 className="text-lg font-bold text-slate-900">
              Assessment {data.assessment_id} ({data.document_id})
            </h1>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <span className="px-2.5 py-1 rounded bg-slate-200 text-slate-900 font-medium">{data.priority}</span>
            <span className="px-2.5 py-1 rounded bg-teal-100 text-teal-950 font-medium">Decision: {data.final_decision}</span>
          </div>
        </div>

        <div className="grid lg:grid-cols-12 gap-6">
          {/* Left: Side-by-side Document Preview */}
          <section aria-label="Submitted invoice preview" className="lg:col-span-5 bg-white border border-slate-200 rounded-lg p-4 shadow-xs space-y-3">
            <h2 className="text-sm font-semibold text-slate-900">Original Submitted Evidence</h2>
            <div className="border border-slate-200 rounded bg-slate-100 overflow-hidden flex items-center justify-center min-h-[380px]">
              <img
                src={`/api/loantrack/v1/documents/${data.document_id}/file`}
                alt={`Invoice document ${data.document_id}`}
                className="max-h-[540px] w-auto object-contain"
              />
            </div>
            <div className="text-xs text-slate-600 space-y-1">
              <div>Loan ID: <span className="font-medium text-slate-900">{data.loan_id}</span></div>
              <div>Beneficiary Ref: <span className="font-medium text-slate-900">{data.beneficiary_ref_id}</span></div>
              <div>Duplicate Signal: <span className="font-medium text-slate-900">{data.duplicate_signals?.status || "NO_MATCH_FOUND"}</span></div>
              <div>Budget Status: <span className="font-medium text-slate-900">{data.signals?.budget_validation || "UNKNOWN"}</span></div>
            </div>
          </section>

          {/* Right: Extracted Info, Explanations & Official Decision */}
          <div className="lg:col-span-7 space-y-5">
            <section className="bg-white border border-slate-200 rounded-lg p-4 shadow-xs space-y-3">
              <h2 className="text-sm font-semibold text-slate-900">Extracted Invoice &amp; Line Items</h2>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs bg-slate-50 p-3 rounded border border-slate-200">
                <div><span className="text-slate-500 block">Supplier</span><span className="font-medium">{data.extraction_results?.supplier?.name?.value || "—"}</span></div>
                <div><span className="text-slate-500 block">Invoice #</span><span className="font-medium">{data.extraction_results?.invoice?.number?.value || "—"}</span></div>
                <div><span className="text-slate-500 block">Date</span><span className="font-medium">{data.extraction_results?.invoice?.date?.value || "—"}</span></div>
                <div><span className="text-slate-500 block">Grand Total</span><span className="font-medium">₹{data.extraction_results?.financial_summary?.grand_total?.value ?? "—"}</span></div>
              </div>

              {annStatus && <div className="text-xs text-teal-800 bg-teal-50 border border-teal-200 rounded p-2">{annStatus}</div>}

              <div className="space-y-2">
                {lineItems.map((li: Record<string, any>, idx: number) => {
                  const cls = clsList[idx] || {};
                  const mat = matchList[idx] || {};
                  return (
                    <div key={idx} className="border border-slate-200 rounded p-3 text-xs space-y-1.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold text-slate-900">{li.description}</span>
                        <button
                          type="button"
                          onClick={() => sendToGoldQueue(idx)}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded border border-slate-300 hover:bg-slate-100 text-slate-700"
                        >
                          <Tag className="w-3 h-3" aria-hidden="true" /> Queue for Gold Annotation
                        </button>
                      </div>
                      <div className="text-slate-600">
                        Qty: {li.quantity ?? "—"} | Unit Price: {li.unit_price ?? "—"} | Line Total: ₹{li.line_total ?? "—"} | OCR Conf: {li.extraction_confidence ?? "—"}
                      </div>
                      <div className="flex flex-wrap gap-2 pt-1">
                        <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-800">
                          Category: {cls.predicted_category || "unknown"} ({cls.confidence != null ? Number(cls.confidence).toFixed(2) : "—"})
                        </span>
                        <span className="px-2 py-0.5 rounded bg-teal-50 text-teal-900 border border-teal-200">
                          Purpose Match: {mat.matching_status || "UNKNOWN"}
                        </span>
                      </div>
                      {mat.explanation && <div className="text-slate-600">{mat.explanation}</div>}
                    </div>
                  );
                })}
              </div>
            </section>

            <section className="bg-white border border-slate-200 rounded-lg p-4 shadow-xs space-y-2">
              <h2 className="text-sm font-semibold text-slate-900 flex items-center gap-1.5">
                <AlertCircle className="w-4 h-4 text-amber-600" aria-hidden="true" />
                <span>Explainable Review Signals ({data.review_status})</span>
              </h2>
              <ul className="space-y-1.5 text-xs">
                {(data.reasons || []).map((r: Record<string, string>, i: number) => (
                  <li key={i} className="bg-slate-50 border border-slate-200 rounded p-2">
                    <span className="font-semibold text-slate-900">[{r.code}]</span> {r.explanation}{" "}
                    <span className="text-slate-500">(Source: {r.source})</span>
                  </li>
                ))}
              </ul>
            </section>

            <section className="bg-white border border-slate-200 rounded-lg p-4 shadow-xs space-y-3">
              <h2 className="text-sm font-semibold text-slate-900">Record Authorised Human Decision</h2>
              <div className="space-y-2 text-xs">
                <label htmlFor="decision-sel" className="block font-medium text-slate-700">Official Decision</label>
                <select
                  id="decision-sel"
                  value={decision}
                  onChange={(e) => { setDecision(e.target.value); setConfirmPending(false); }}
                  className="w-full border border-slate-300 rounded px-3 py-2 text-sm"
                >
                  <option value="VERIFIED">VERIFIED</option>
                  <option value="ADDITIONAL_INFORMATION_REQUESTED">ADDITIONAL_INFORMATION_REQUESTED</option>
                  <option value="REJECTED_AFTER_HUMAN_REVIEW">REJECTED_AFTER_HUMAN_REVIEW</option>
                  <option value="ESCALATED">ESCALATED</option>
                </select>
                <label htmlFor="decision-reason" className="block font-medium text-slate-700">Decision Reason (Required)</label>
                <textarea
                  id="decision-reason"
                  rows={2}
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  placeholder="Cite supporting evidence or discrepancy..."
                  className="w-full border border-slate-300 rounded px-3 py-2 text-sm"
                />
                {msg && <div className="text-teal-800 bg-teal-50 border border-teal-200 rounded p-2">{msg}</div>}
                {!confirmPending ? (
                  <button
                    type="button"
                    disabled={reason.trim().length < 3}
                    onClick={() => {
                      if (decision === "VERIFIED" || decision === "REJECTED_AFTER_HUMAN_REVIEW") {
                        setConfirmPending(true);
                      } else {
                        submitDecision();
                      }
                    }}
                    className="px-4 py-2 bg-[#0f1e36] hover:bg-slate-800 text-white rounded text-sm font-medium disabled:opacity-50"
                  >
                    Record Decision
                  </button>
                ) : (
                  <div className="bg-amber-50 border border-amber-300 rounded p-3 space-y-2">
                    <div className="font-medium text-amber-950">
                      Confirm action: Set decision to {decision} as {user?.userId}?
                    </div>
                    <div className="flex gap-2">
                      <button type="button" onClick={submitDecision} className="px-3 py-1.5 bg-teal-700 text-white rounded">Confirm</button>
                      <button type="button" onClick={() => setConfirmPending(false)} className="px-3 py-1.5 bg-white border border-slate-300 rounded">Cancel</button>
                    </div>
                  </div>
                )}
              </div>

              {(data.human_reviewer_history || []).length > 0 && (
                <div className="pt-3 border-t border-slate-200 space-y-1.5">
                  <div className="text-xs font-semibold text-slate-700 flex items-center gap-1">
                    <CheckCircle2 className="w-3.5 h-3.5 text-teal-700" aria-hidden="true" /> Append-Only Human Audit History
                  </div>
                  {data.human_reviewer_history.map((h: Record<string, string>, idx: number) => (
                    <div key={idx} className="text-xs bg-slate-50 border border-slate-200 rounded p-2">
                      <span className="font-semibold">{h.decision}</span> by {h.reviewer_id} — {h.reason}{" "}
                      <span className="text-slate-500">({h.timestamp})</span>
                    </div>
                  ))}
                </div>
              )}

              {timeline.length > 0 && (
                <div className="pt-3 border-t border-slate-200 space-y-1.5">
                  <div className="text-xs font-semibold text-slate-700 flex items-center gap-1">
                    <Clock className="w-3.5 h-3.5 text-teal-700" aria-hidden="true" /> Document Processing &amp; Workflow Timeline
                  </div>
                  {timeline.map((ev) => (
                    <div key={ev.event_id} className="text-xs bg-slate-50 border border-slate-200 rounded p-2">
                      <span className="font-semibold">[{ev.stage}] {ev.event_type}</span> — {ev.summary}{" "}
                      <span className="text-slate-500">({ev.actor_id}, {ev.created_at})</span>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </div>
        </div>
      </main>
    </div>
  );
}
