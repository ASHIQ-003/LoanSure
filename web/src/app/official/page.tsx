"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Navbar } from "@/components/Navbar";
import { GovFooter } from "@/components/GovShell";
import { useLanguage } from "@/lib/i18n";
import { Database, Filter, ChevronLeft, ChevronRight, ArrowRight, ClipboardCheck } from "lucide-react";

interface Overview {
  total_registered_cases: number;
  total_assessments: number;
  awaiting_review: number;
  additional_info_requests: number;
  duplicate_reviews: number;
  purpose_mismatch_reviews: number;
  completed_human_reviews: number;
}

interface AssessmentSummary {
  assessment_id: string;
  loan_id: string;
  beneficiary_ref_id: string;
  document_id: string;
  assessment_timestamp: string;
  review_status: string;
  priority: string;
  final_decision: string;
  extraction_results?: {
    supplier?: { name?: { value?: string } };
    financial_summary?: { grand_total?: { value?: number } };
  };
}

export default function OfficialDashboardPage() {
  const router = useRouter();
  const { t } = useLanguage();
  const [user, setUser] = useState<{ userId: string; displayName: string; role: string } | null>(null);
  const [overview, setOverview] = useState<Overview | null>(null);
  const [items, setItems] = useState<AssessmentSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [priority, setPriority] = useState("");
  const [reviewStatus, setReviewStatus] = useState("");
  const [finalDecision, setFinalDecision] = useState("");
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const [seeding, setSeeding] = useState(false);
  const limit = 10;

  const fetchDashboard = useCallback(async (signal?: AbortSignal) => {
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

    const qs = new URLSearchParams({ limit: String(limit), offset: String(offset) });
    if (priority) qs.set("priority", priority);
    if (reviewStatus) qs.set("review_status", reviewStatus);
    if (finalDecision) qs.set("final_decision", finalDecision);
    if (search.trim()) qs.set("search", search.trim());

    const [oRes, aRes] = await Promise.all([
      fetch("/api/loantrack/v1/overview", { signal }),
      fetch(`/api/loantrack/v1/assessments?${qs.toString()}`, { signal }),
    ]);
    if (oRes.ok) setOverview(await oRes.json());
    if (aRes.ok) {
      const aJson = await aRes.json();
      setItems(aJson.items || []);
      setTotal(aJson.total || 0);
    }
  }, [finalDecision, offset, priority, reviewStatus, router, search]);

  useEffect(() => {
    const controller = new AbortController();
    fetchDashboard(controller.signal).catch((err) => {
      if (err?.name !== "AbortError") {
        // Ignore aborted requests on unmount/filter change
      }
    });
    return () => controller.abort();
  }, [fetchDashboard]);

  async function handleSeedDemo() {
    setSeeding(true);
    await fetch("/api/loantrack/v1/demo/seed", { method: "POST" });
    setOffset(0);
    await fetchDashboard();
    setSeeding(false);
  }

  return (
    <div className="min-h-screen bg-[#f4f6f9] flex flex-col">
      <Navbar user={user} />
      <main id="main-content" className="max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6 flex-1">
        <div className="bg-white border border-slate-300 border-l-4 border-l-[#0b2545] rounded-md p-4 shadow-xs flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#1e40af]">
              {t("officialConsole")}
            </div>
            <h1 className="text-xl font-bold text-slate-900">{t("officialTitle")}</h1>
            <p className="text-xs text-slate-600 mt-0.5">
              Review priorities assist officer triage only and are never automated findings of fraud. Escalate cases requiring field verification for physical inspection.
            </p>
          </div>
          <button
            type="button"
            onClick={handleSeedDemo}
            disabled={seeding}
            className="inline-flex items-center gap-2 px-4 py-2 rounded bg-[#0b2545] hover:bg-[#133560] text-white text-xs font-semibold disabled:opacity-50 transition"
          >
            <Database className="w-4 h-4 text-[#FF9933]" aria-hidden="true" />
            <span>{seeding ? "Seeding Demo..." : t("loadDemo")}</span>
          </button>
        </div>

        {overview && (
          <section aria-label="Overview metrics" className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            {[
              ["Registered Cases", overview.total_registered_cases, "border-t-[#0b2545]"],
              ["Awaiting Review", overview.awaiting_review, "border-t-[#1e40af]"],
              ["Info Requested", overview.additional_info_requests, "border-t-[#FF9933]"],
              ["Duplicate Reviews", overview.duplicate_reviews, "border-t-red-600"],
              ["Purpose Mismatch", overview.purpose_mismatch_reviews, "border-t-amber-600"],
              ["Completed Reviews", overview.completed_human_reviews, "border-t-[#138808]"],
            ].map(([label, val, accent]) => (
              <div key={String(label)} className={`bg-white border border-slate-300 border-t-4 ${accent} rounded-md p-3.5 shadow-xs`}>
                <div className="text-xs font-medium text-slate-600">{label}</div>
                <div className="text-2xl font-bold text-slate-900 mt-1 tabular-nums">{val}</div>
              </div>
            ))}
          </section>
        )}

        <div className="flex flex-wrap items-center gap-2" role="tablist" aria-label="Queue view mode">
          <button
            type="button"
            role="tab"
            aria-selected={finalDecision !== "ESCALATED"}
            onClick={() => {
              setOffset(0);
              if (finalDecision === "ESCALATED") setFinalDecision("");
            }}
            className={`px-3.5 py-2 rounded text-xs font-semibold border transition ${
              finalDecision !== "ESCALATED"
                ? "bg-[#0b2545] text-white border-[#0b2545]"
                : "bg-white text-slate-700 border-slate-300 hover:bg-slate-100"
            }`}
          >
            {t("allQueueTab")}
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={finalDecision === "ESCALATED"}
            onClick={() => {
              setOffset(0);
              setFinalDecision("ESCALATED");
            }}
            className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded text-xs font-semibold border transition ${
              finalDecision === "ESCALATED"
                ? "bg-[#7f1d1d] text-white border-[#7f1d1d]"
                : "bg-white text-slate-700 border-slate-300 hover:bg-slate-100"
            }`}
          >
            <ClipboardCheck className="w-3.5 h-3.5" aria-hidden="true" />
            <span>{t("escalatedTab")}</span>
          </button>
        </div>

        <section aria-labelledby="queue-heading" className="bg-white border border-slate-300 border-t-4 border-t-[#1e40af] rounded-md p-5 shadow-xs space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 id="queue-heading" className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Filter className="w-4 h-4 text-[#1e40af]" aria-hidden="true" />
              <span>{t("queueHeading")} ({total})</span>
            </h2>
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <select aria-label="Filter by priority" value={priority} onChange={(e) => { setOffset(0); setPriority(e.target.value); }} className="border border-slate-300 rounded px-2.5 py-1.5">
                <option value="">All Priorities</option>
                <option value="PRIORITY_1">PRIORITY_1</option>
                <option value="PRIORITY_2">PRIORITY_2</option>
                <option value="PRIORITY_3">PRIORITY_3</option>
              </select>
              <select aria-label="Filter by review status" value={reviewStatus} onChange={(e) => { setOffset(0); setReviewStatus(e.target.value); }} className="border border-slate-300 rounded px-2.5 py-1.5">
                <option value="">All Review Statuses</option>
                <option value="POSSIBLE_DUPLICATE_REVIEW">POSSIBLE_DUPLICATE_REVIEW</option>
                <option value="PURPOSE_MISMATCH_REVIEW">PURPOSE_MISMATCH_REVIEW</option>
                <option value="DOCUMENT_VALIDATION_REVIEW">DOCUMENT_VALIDATION_REVIEW</option>
                <option value="ADDITIONAL_INFORMATION_REQUIRED">ADDITIONAL_INFORMATION_REQUIRED</option>
                <option value="NO_IMMEDIATE_REVIEW_FLAG">NO_IMMEDIATE_REVIEW_FLAG</option>
              </select>
              <select aria-label="Filter by completion status" value={finalDecision} onChange={(e) => { setOffset(0); setFinalDecision(e.target.value); }} className="border border-slate-300 rounded px-2.5 py-1.5">
                <option value="">All Decisions</option>
                <option value="PENDING">PENDING</option>
                <option value="VERIFIED">VERIFIED</option>
                <option value="ADDITIONAL_INFORMATION_REQUESTED">ADDITIONAL_INFORMATION_REQUESTED</option>
                <option value="REJECTED_AFTER_HUMAN_REVIEW">REJECTED_AFTER_HUMAN_REVIEW</option>
                <option value="ESCALATED">ESCALATED</option>
              </select>
              <form onSubmit={(e) => { e.preventDefault(); setOffset(0); fetchDashboard(); }} className="flex gap-1">
                <input
                  aria-label="Search assessments"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search vendor / doc..."
                  className="border border-slate-300 rounded px-2.5 py-1.5 w-40"
                />
                <button type="submit" className="px-2.5 py-1.5 bg-[#0f1e36] text-white rounded">Go</button>
              </form>
            </div>
          </div>

          {items.length === 0 ? (
            <div className="text-sm text-slate-600 py-8 text-center border border-dashed border-slate-200 rounded">
              No assessments match the current filter. Click &ldquo;Load Fictional Demo (DEMO-BEN-001)&rdquo; above to populate sample cases.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm border-collapse">
                <thead>
                  <tr className="bg-[#0b2545] text-white text-xs uppercase">
                    <th className="py-2.5 px-3">{t("colAssessmentDoc")}</th>
                    <th className="py-2.5 px-3">{t("colBeneficiaryLoan")}</th>
                    <th className="py-2.5 px-3">{t("colVendorTotal")}</th>
                    <th className="py-2.5 px-3">{t("colPriority")}</th>
                    <th className="py-2.5 px-3">{t("colMachineStatus")}</th>
                    <th className="py-2.5 px-3">{t("colHumanDecision")}</th>
                    <th className="py-2.5 px-3 text-right">{t("colAction")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {items.map((it) => (
                    <tr key={it.assessment_id} className="hover:bg-slate-50">
                      <td className="py-2.5 pr-3">
                        <div className="font-medium text-slate-900">{it.document_id}</div>
                        <div className="text-xs text-slate-500">{it.assessment_id}</div>
                      </td>
                      <td className="py-2.5 pr-3">
                        <div className="text-slate-900">{it.beneficiary_ref_id}</div>
                        <div className="text-xs text-slate-500">{it.loan_id}</div>
                      </td>
                      <td className="py-2.5 pr-3">
                        <div className="text-slate-900">{it.extraction_results?.supplier?.name?.value || "Not detected"}</div>
                        <div className="text-xs text-slate-600">
                          {it.extraction_results?.financial_summary?.grand_total?.value != null
                            ? `₹${it.extraction_results.financial_summary.grand_total.value.toLocaleString("en-IN")}`
                            : "—"}
                        </div>
                      </td>
                      <td className="py-2.5 pr-3">
                        <span className={`px-2 py-0.5 rounded text-xs font-medium ${
                          it.priority === "PRIORITY_1" ? "bg-red-100 text-red-900" :
                          it.priority === "PRIORITY_2" ? "bg-amber-100 text-amber-900" :
                          "bg-slate-100 text-slate-800"
                        }`}>
                          {it.priority}
                        </span>
                      </td>
                      <td className="py-2.5 pr-3 text-xs text-slate-700">{it.review_status}</td>
                      <td className="py-2.5 pr-3 text-xs font-medium text-slate-900">{it.final_decision}</td>
                      <td className="py-2.5 text-right">
                        <Link
                          href={`/official/assessments/${it.assessment_id}`}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-[#0f1e36] hover:bg-slate-800 text-white text-xs"
                        >
                          <span>{t("reviewBtn")}</span>
                          <ArrowRight className="w-3 h-3" aria-hidden="true" />
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="flex items-center justify-between pt-2 text-xs text-slate-600">
            <span>Showing {items.length === 0 ? 0 : offset + 1}–{offset + items.length} of {total}</span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - limit))}
                className="inline-flex items-center gap-1 px-2.5 py-1 border border-slate-300 rounded disabled:opacity-40"
              >
                <ChevronLeft className="w-3.5 h-3.5" aria-hidden="true" /> Prev
              </button>
              <button
                type="button"
                disabled={offset + limit >= total}
                onClick={() => setOffset(offset + limit)}
                className="inline-flex items-center gap-1 px-2.5 py-1 border border-slate-300 rounded disabled:opacity-40"
              >
                Next <ChevronRight className="w-3.5 h-3.5" aria-hidden="true" />
              </button>
            </div>
          </div>
        </section>
      </main>
      <GovFooter />
    </div>
  );
}
