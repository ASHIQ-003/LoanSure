"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Navbar } from "@/components/Navbar";
import { GovFooter } from "@/components/GovShell";
import { validateGstin } from "@/lib/gstin";
import { useLanguage } from "@/lib/i18n";
import { ArrowLeft, CheckCircle2, AlertCircle, Tag, ClipboardCheck } from "lucide-react";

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
  const { t } = useLanguage();
  const [user, setUser] = useState<{ userId: string; displayName: string; role: string } | null>(null);
  const [data, setData] = useState<Record<string, any> | null>(null);
  const [decision, setDecision] = useState("VERIFIED");
  const [reason, setReason] = useState("");
  const [confirmPending, setConfirmPending] = useState(false);
  const [msg, setMsg] = useState("");
  const [annStatus, setAnnStatus] = useState("");
  const [imgError, setImgError] = useState(false);
  const [inspectionChecks, setInspectionChecks] = useState({
    assetPresent: false,
    serialMatches: false,
    premisesActive: false,
  });
  const [districtBlock, setDistrictBlock] = useState("");
  const [gpsLocation, setGpsLocation] = useState("");
  const [inspectionPhoto, setInspectionPhoto] = useState<File | null>(null);

  const load = useCallback(async (signal?: AbortSignal) => {
    const sRes = await fetch("/api/auth/session", { signal });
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

    const res = await fetch(`/api/loantrack/v1/assessments/${id}`, { signal });
    if (res.ok) {
      setData(await res.json());
    }
  }, [id, router]);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal).catch((err) => {
      if (err?.name !== "AbortError") {
        // Ignore aborted fetches
      }
    });
    return () => controller.abort();
  }, [load]);

  async function submitDecision() {
    setMsg("");
    const inspectionParts: string[] = [];
    if (data?.final_decision === "ESCALATED" || decision === "ESCALATED") {
      if (districtBlock.trim()) inspectionParts.push(`District/Block: ${districtBlock.trim()}`);
      if (gpsLocation.trim()) inspectionParts.push(`GPS/Site: ${gpsLocation.trim()}`);
      const checks: string[] = [];
      if (inspectionChecks.assetPresent) checks.push("AssetPresent=YES");
      if (inspectionChecks.serialMatches) checks.push("SerialMatch=YES");
      if (inspectionChecks.premisesActive) checks.push("PremisesActive=YES");
      if (checks.length > 0) inspectionParts.push(`FieldChecklist[${checks.join(", ")}]`);
      if (inspectionPhoto && data) {
        const fd = new FormData();
        fd.append("loan_id", String(data.loan_id || ""));
        fd.append("beneficiary_ref_id", String(data.beneficiary_ref_id || ""));
        fd.append("parent_submission_id", String(data.document_id || ""));
        fd.append("submission_type", "FIELD_INSPECTION_PHOTO");
        fd.append(
          "notes",
          `Field inspection site photo${districtBlock.trim() ? ` | District/Block: ${districtBlock.trim()}` : ""}${gpsLocation.trim() ? ` | GPS: ${gpsLocation.trim()}` : ""}`
        );
        fd.append("file", inspectionPhoto);
        const upRes = await fetch("/api/loantrack/v1/submissions/respond", { method: "POST", body: fd });
        if (upRes.ok) {
          const upJson = await upRes.json();
          const photoDocId = upJson?.submission?.document_id;
          if (photoDocId) inspectionParts.push(`SitePhoto=${photoDocId}`);
        }
      }
    }
    const finalReason = inspectionParts.length > 0
      ? `${reason.trim()} | ${inspectionParts.join(" | ")}`
      : reason;

    const res = await fetch(`/api/loantrack/v1/assessments/${id}/review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        reviewer_id: user?.userId || "OFFICIAL",
        decision,
        reason: finalReason,
      }),
    });
    if (res.ok) {
      setData(await res.json());
      setReason("");
      setInspectionPhoto(null);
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
  const gstinCheck = validateGstin(data.extraction_results?.supplier?.gstin?.value);

  return (
    <div className="min-h-screen bg-[#f4f6f9] flex flex-col">
      <Navbar user={user} />
      <main id="main-content" className="max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6 flex-1">
        <div className="bg-white border border-slate-300 border-l-4 border-l-[#0b2545] rounded-md p-4 shadow-xs flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Link href="/official" className="inline-flex items-center gap-1 text-xs font-medium text-[#1e40af] hover:underline">
              <ArrowLeft className="w-4 h-4" aria-hidden="true" /> {t("backToQueue")}
            </Link>
            <h1 className="text-lg font-bold text-slate-900">
              Assessment {data.assessment_id} ({data.document_id})
            </h1>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <span className="px-2.5 py-1 rounded bg-slate-200 text-slate-900 font-semibold">{data.priority}</span>
            <span className="px-2.5 py-1 rounded bg-emerald-100 text-emerald-950 border border-emerald-300 font-semibold">Decision: {data.final_decision}</span>
          </div>
        </div>

        <div className="grid lg:grid-cols-12 gap-6">
          {/* Left: Side-by-side Document Preview */}
          <section aria-label="Submitted invoice preview" className="lg:col-span-5 bg-white border border-slate-300 border-t-4 border-t-[#0b2545] rounded-md p-4 shadow-xs space-y-3">
            <h2 className="text-sm font-bold text-slate-900">{t("originalEvidence")}</h2>
            <div className="border border-slate-200 rounded bg-slate-100 overflow-hidden flex items-center justify-center min-h-[380px]">
              {!imgError ? (
                <img
                  src={`/api/loantrack/v1/documents/${data.document_id}/file`}
                  alt={`Invoice document ${data.document_id}`}
                  loading="lazy"
                  onError={() => setImgError(true)}
                  className="max-h-[540px] w-auto object-contain"
                />
              ) : (
                <div className="p-6 text-center text-xs text-slate-600">
                  Preview unavailable for document {data.document_id}.
                </div>
              )}
            </div>
            <div className="text-xs text-slate-600 space-y-1.5">
              <div>Loan ID: <span className="font-medium text-slate-900">{data.loan_id}</span></div>
              <div>Beneficiary Ref: <span className="font-medium text-slate-900">{data.beneficiary_ref_id}</span></div>
              <div>Duplicate Signal: <span className="font-medium text-slate-900">{data.duplicate_signals?.status || "NO_MATCH_FOUND"}</span></div>
              <div>Budget Status: <span className="font-medium text-slate-900">{data.signals?.budget_validation || "UNKNOWN"}</span></div>
              <div className="pt-1 flex flex-wrap items-center gap-1.5">
                <span>Supplier GSTIN:</span>
                <span className="font-mono font-medium text-slate-900">{gstinCheck.normalized || "—"}</span>
                <span
                  className={`px-2 py-0.5 rounded text-[11px] font-semibold border ${
                    gstinCheck.validChecksum
                      ? "bg-emerald-50 text-emerald-900 border-emerald-300"
                      : gstinCheck.present
                        ? "bg-amber-50 text-amber-900 border-amber-300"
                        : "bg-slate-100 text-slate-700 border-slate-300"
                  }`}
                >
                  {gstinCheck.label}
                </span>
              </div>
            </div>
          </section>

          {/* Right: Extracted Info, Explanations & Official Decision */}
          <div className="lg:col-span-7 space-y-5">
            <section className="bg-white border border-slate-300 border-t-4 border-t-[#1e40af] rounded-md p-4 shadow-xs space-y-3">
              <h2 className="text-sm font-bold text-slate-900">{t("extractedInvoice")}</h2>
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

            <section className="bg-white border border-slate-300 border-t-4 border-t-[#FF9933] rounded-md p-4 shadow-xs space-y-2">
              <h2 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
                <AlertCircle className="w-4 h-4 text-amber-600" aria-hidden="true" />
                <span>{t("explainableSignals")} ({data.review_status})</span>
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

            <section className="bg-white border border-slate-300 border-t-4 border-t-[#138808] rounded-md p-4 shadow-xs space-y-3">
              <h2 className="text-sm font-bold text-slate-900">{t("recordDecisionHeading")}</h2>
              {(data.final_decision === "ESCALATED" || decision === "ESCALATED") && (
                <div className="bg-red-50 border border-red-200 rounded p-3 text-xs space-y-2.5">
                  <div className="font-semibold text-red-950 flex items-center gap-1.5">
                    <ClipboardCheck className="w-4 h-4 text-[#7f1d1d]" aria-hidden="true" />
                    <span>{t("escalationBanner")}</span>
                  </div>
                  <div className="grid sm:grid-cols-2 gap-2">
                    <input
                      type="text"
                      value={districtBlock}
                      onChange={(e) => setDistrictBlock(e.target.value)}
                      placeholder="District / Taluk / Block (e.g., Madurai North)"
                      aria-label="District or Block"
                      className="px-2.5 py-1.5 bg-white border border-red-200 rounded text-xs"
                    />
                    <input
                      type="text"
                      value={gpsLocation}
                      onChange={(e) => setGpsLocation(e.target.value)}
                      placeholder="GPS / Site Ref (e.g., 9.9252° N, 78.1198° E)"
                      aria-label="GPS or Site Reference"
                      className="px-2.5 py-1.5 bg-white border border-red-200 rounded text-xs"
                    />
                  </div>
                  <div className="grid sm:grid-cols-3 gap-2 text-slate-800">
                    <label className="flex items-center gap-1.5">
                      <input
                        type="checkbox"
                        checked={inspectionChecks.assetPresent}
                        onChange={(e) => setInspectionChecks((p) => ({ ...p, assetPresent: e.target.checked }))}
                      />
                      <span>Asset physically present</span>
                    </label>
                    <label className="flex items-center gap-1.5">
                      <input
                        type="checkbox"
                        checked={inspectionChecks.serialMatches}
                        onChange={(e) => setInspectionChecks((p) => ({ ...p, serialMatches: e.target.checked }))}
                      />
                      <span>Serial / model matches bill</span>
                    </label>
                    <label className="flex items-center gap-1.5">
                      <input
                        type="checkbox"
                        checked={inspectionChecks.premisesActive}
                        onChange={(e) => setInspectionChecks((p) => ({ ...p, premisesActive: e.target.checked }))}
                      />
                      <span>Business active at site</span>
                    </label>
                  </div>
                  <div>
                    <label htmlFor="inspection-photo" className="block font-medium text-red-950 mb-1">
                      Geo-Tagged Site Visit Photo (optional, JPG/PNG/PDF)
                    </label>
                    <input
                      id="inspection-photo"
                      type="file"
                      accept=".jpg,.jpeg,.png,.pdf"
                      onChange={(e) => setInspectionPhoto(e.target.files?.[0] || null)}
                      className="block w-full text-xs text-slate-700 file:mr-2 file:py-1 file:px-2.5 file:rounded file:border file:border-red-300 file:bg-white file:text-red-950"
                    />
                  </div>
                </div>
              )}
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
                    className="px-4 py-2 bg-[#0b2545] hover:bg-[#133560] text-white rounded text-sm font-semibold disabled:opacity-50 transition"
                  >
                    {t("recordDecisionBtn")}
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
            </section>
          </div>
        </div>
      </main>
      <GovFooter />
    </div>
  );
}
