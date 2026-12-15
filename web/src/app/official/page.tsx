"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Navbar } from "@/components/Navbar";
import { GovFooter } from "@/components/GovShell";
import { formatEnumLabel, useLanguage } from "@/lib/i18n";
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
  const { lang, t } = useLanguage();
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
        <div className="bg-white border border-slate-400 shadow-xs">
          <div className="bg-[#003366] text-white px-4 py-2.5 flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-amber-300">
                {t("officialConsole")}
              </div>
              <h1 className="text-lg sm:text-xl font-bold">{t("officialTitle")}</h1>
            </div>
            <button
              type="button"
              onClick={handleSeedDemo}
              disabled={seeding}
              className="inline-flex items-center gap-2 px-4 py-2 bg-[#7F1D1D] hover:bg-[#991b1b] text-white text-xs font-semibold border border-amber-300/40 disabled:opacity-50 transition"
            >
              <Database className="w-4 h-4 text-amber-300" aria-hidden="true" />
              <span>{seeding ? t("seedingDemo") : t("loadDemo")}</span>
            </button>
          </div>
          <div className="px-4 py-2.5 bg-slate-50 text-xs sm:text-sm text-slate-700 border-t border-slate-300">
            {t("officialSubtitle")}
          </div>
        </div>

        {overview && (
          <section aria-label="Overview metrics" className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            {[
              [t("kpiRegistered"), overview.total_registered_cases, "text-[#003366]"],
              [t("kpiAwaiting"), overview.awaiting_review, "text-[#1e40af]"],
              [t("kpiInfoReq"), overview.additional_info_requests, "text-[#b45309]"],
              [t("kpiDuplicate"), overview.duplicate_reviews, "text-[#7F1D1D]"],
              [t("kpiMismatch"), overview.purpose_mismatch_reviews, "text-amber-700"],
              [t("kpiCompleted"), overview.completed_human_reviews, "text-[#138808]"],
            ].map(([label, val, color]) => (
              <div key={String(label)} className="bg-white border border-slate-400 p-3.5 shadow-xs">
                <div className="text-xs font-semibold text-slate-700">{label}</div>
                <div className={`text-2xl font-bold mt-1 tabular-nums ${color}`}>{val}</div>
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
            className={`px-4 py-2 text-xs sm:text-sm font-bold border transition ${
              finalDecision !== "ESCALATED"
                ? "bg-[#003366] text-white border-[#003366]"
                : "bg-white text-slate-700 border-slate-400 hover:bg-slate-100"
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
            className={`inline-flex items-center gap-1.5 px-4 py-2 text-xs sm:text-sm font-bold border transition ${
              finalDecision === "ESCALATED"
                ? "bg-[#7F1D1D] text-white border-[#7F1D1D]"
                : "bg-white text-slate-700 border-slate-400 hover:bg-slate-100"
            }`}
          >
            <ClipboardCheck className="w-4 h-4" aria-hidden="true" />
            <span>{t("escalatedTab")}</span>
          </button>
        </div>

        <section aria-labelledby="queue-heading" className="bg-white border border-slate-400 shadow-xs">
          <div className="bg-slate-200 border-b border-slate-300 px-4 py-3 flex flex-wrap items-center justify-between gap-3">
            <h2 id="queue-heading" className="text-sm sm:text-base font-bold text-[#003366] flex items-center gap-2">
              <Filter className="w-4 h-4" aria-hidden="true" />
              <span>{t("queueHeading")} ({total})</span>
            </h2>
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <select aria-label="Filter by priority" value={priority} onChange={(e) => { setOffset(0); setPriority(e.target.value); }} className="border border-slate-300 px-2.5 py-1.5 bg-white">
                <option value="">{t("allPriorities")}</option>
                <option value="PRIORITY_1">{formatEnumLabel("PRIORITY_1", lang)}</option>
                <option value="PRIORITY_2">{formatEnumLabel("PRIORITY_2", lang)}</option>
                <option value="PRIORITY_3">{formatEnumLabel("PRIORITY_3", lang)}</option>
              </select>
              <select aria-label="Filter by review status" value={reviewStatus} onChange={(e) => { setOffset(0); setReviewStatus(e.target.value); }} className="border border-slate-300 px-2.5 py-1.5 bg-white">
                <option value="">{t("allReviewStatuses")}</option>
                <option value="POSSIBLE_DUPLICATE_REVIEW">{formatEnumLabel("POSSIBLE_DUPLICATE_REVIEW", lang)}</option>
                <option value="PURPOSE_MISMATCH_REVIEW">{formatEnumLabel("PURPOSE_MISMATCH_REVIEW", lang)}</option>
                <option value="DOCUMENT_VALIDATION_REVIEW">{formatEnumLabel("DOCUMENT_VALIDATION_REVIEW", lang)}</option>
                <option value="ADDITIONAL_INFORMATION_REQUIRED">{formatEnumLabel("ADDITIONAL_INFORMATION_REQUIRED", lang)}</option>
                <option value="NO_IMMEDIATE_REVIEW_FLAG">{formatEnumLabel("NO_IMMEDIATE_REVIEW_FLAG", lang)}</option>
              </select>
              <select aria-label="Filter by completion status" value={finalDecision} onChange={(e) => { setOffset(0); setFinalDecision(e.target.value); }} className="border border-slate-300 px-2.5 py-1.5 bg-white">
                <option value="">{t("allDecisions")}</option>
                <option value="PENDING">{formatEnumLabel("PENDING", lang)}</option>
                <option value="VERIFIED">{formatEnumLabel("VERIFIED", lang)}</option>
                <option value="ADDITIONAL_INFORMATION_REQUESTED">{formatEnumLabel("ADDITIONAL_INFORMATION_REQUESTED", lang)}</option>
                <option value="REJECTED_AFTER_HUMAN_REVIEW">{formatEnumLabel("REJECTED_AFTER_HUMAN_REVIEW", lang)}</option>
                <option value="ESCALATED">{formatEnumLabel("ESCALATED", lang)}</option>
              </select>
              <form onSubmit={(e) => { e.preventDefault(); setOffset(0); fetchDashboard(); }} className="flex gap-1">
                <input
                  aria-label="Search assessments"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder={t("searchPlaceholder")}
                  className="border border-slate-300 px-2.5 py-1.5 w-40 bg-white"
                />
                <button type="submit" className="px-2.5 py-1.5 bg-[#003366] text-white font-semibold">{t("goBtn")}</button>
              </form>
            </div>
          </div>

          <div className="p-4 space-y-4">
          {items.length === 0 ? (
            <div className="text-sm text-slate-600 py-8 text-center border border-dashed border-slate-300">
              {t("emptyQueueMsg")}
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm border border-slate-300 border-collapse">
                <thead>
                  <tr className="bg-[#003366] text-white text-xs uppercase">
                    <th className="py-2.5 px-3 border-r border-blue-900/60">{t("colAssessmentDoc")}</th>
                    <th className="py-2.5 px-3 border-r border-blue-900/60">{t("colBeneficiaryLoan")}</th>
                    <th className="py-2.5 px-3 border-r border-blue-900/60">{t("colVendorTotal")}</th>
                    <th className="py-2.5 px-3 border-r border-blue-900/60">{t("colPriority")}</th>
                    <th className="py-2.5 px-3 border-r border-blue-900/60">{t("colMachineStatus")}</th>
                    <th className="py-2.5 px-3 border-r border-blue-900/60">{t("colHumanDecision")}</th>
                    <th className="py-2.5 px-3 text-right">{t("colAction")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {items.map((it) => (
                    <tr key={it.assessment_id} className="even:bg-slate-50 hover:bg-blue-50/40">
                      <td className="py-2.5 px-3 border-r border-slate-200">
                        <div className="font-semibold text-slate-900">{it.document_id}</div>
                        <div className="text-xs text-slate-600">{it.assessment_id}</div>
                      </td>
                      <td className="py-2.5 px-3 border-r border-slate-200">
                        <div className="text-slate-900">{it.beneficiary_ref_id}</div>
                        <div className="text-xs text-slate-600">{it.loan_id}</div>
                      </td>
                      <td className="py-2.5 px-3 border-r border-slate-200">
                        <div className="text-slate-900">{it.extraction_results?.supplier?.name?.value || "Not detected"}</div>
                        <div className="text-xs text-slate-700 tabular-nums">
                          {it.extraction_results?.financial_summary?.grand_total?.value != null
                            ? `₹${it.extraction_results.financial_summary.grand_total.value.toLocaleString("en-IN")}`
                            : "—"}
                        </div>
                      </td>
                      <td className="py-2.5 px-3 border-r border-slate-200">
                        <span className={`px-2 py-0.5 text-xs font-semibold border ${
                          it.priority === "PRIORITY_1" ? "bg-red-100 text-red-900 border-red-300" :
                          it.priority === "PRIORITY_2" ? "bg-amber-100 text-amber-900 border-amber-300" :
                          "bg-slate-100 text-slate-800 border-slate-300"
                        }`}>
                          {formatEnumLabel(it.priority, lang)}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 text-xs text-slate-800 border-r border-slate-200">{formatEnumLabel(it.review_status, lang)}</td>
                      <td className="py-2.5 px-3 text-xs font-semibold text-slate-900 border-r border-slate-200">{formatEnumLabel(it.final_decision, lang)}</td>
                      <td className="py-2.5 px-3 text-right">
                        <Link
                          href={`/official/assessments/${it.assessment_id}`}
                          className="inline-flex items-center gap-1 px-3 py-1.5 bg-[#003366] hover:bg-[#002244] text-white text-xs font-semibold"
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
            <span>{t("showingLabel")} {items.length === 0 ? 0 : offset + 1}–{offset + items.length} {t("ofLabel")} {total}</span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - limit))}
                className="inline-flex items-center gap-1 px-2.5 py-1 border border-slate-300 disabled:opacity-40"
              >
                <ChevronLeft className="w-3.5 h-3.5" aria-hidden="true" /> {t("prevBtn")}
              </button>
              <button
                type="button"
                disabled={offset + limit >= total}
                onClick={() => setOffset(offset + limit)}
                className="inline-flex items-center gap-1 px-2.5 py-1 border border-slate-300 disabled:opacity-40"
              >
                {t("nextBtn")} <ChevronRight className="w-3.5 h-3.5" aria-hidden="true" />
              </button>
            </div>
          </div>
          </div>
        </section>
      </main>
      <GovFooter />
    </div>
  );
}
