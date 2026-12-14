"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Navbar } from "@/components/Navbar";
import { GovFooter } from "@/components/GovShell";
import { formatEnumLabel, useLanguage } from "@/lib/i18n";
import { Download, Check, AlertTriangle, Scale } from "lucide-react";

const CATEGORIES = [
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

const MATCH_STATUSES = [
  "ALIGNED",
  "POSSIBLY_ALIGNED",
  "NOT_MATCHED_TO_PROVIDED_PLAN",
  "INSUFFICIENT_INFORMATION",
];

interface AnnotationRecord {
  annotation_id: string;
  assessment_id: string;
  document_id: string;
  purchase_description: string;
  predicted_category: string;
  model_cls_confidence: number | null;
  human_category: string;
  human_cls_status: string;
  predicted_matching_status: string;
  human_matching_status: string;
  override_reason?: string;
  reviewer_id: string;
  second_reviewer_id?: string;
  disagreement_flag: boolean;
  adjudication_status: string;
  adjudicated_category?: string;
  adjudicated_matching_status?: string;
  dataset_version: string;
  is_synthetic_demo: boolean;
}

export default function AnnotationsPage() {
  const router = useRouter();
  const { lang, t } = useLanguage();
  const [user, setUser] = useState<{ userId: string; displayName: string; role: string } | null>(null);
  const [annotations, setAnnotations] = useState<AnnotationRecord[]>([]);
  const [desc, setDesc] = useState("");
  const [predCat, setPredCat] = useState("machinery_equipment");
  const [humanCat, setHumanCat] = useState("machinery_equipment");
  const [clsStatus, setClsStatus] = useState("CONFIRMED");
  const [predMatch, setPredMatch] = useState("ALIGNED");
  const [humanMatch, setHumanMatch] = useState("ALIGNED");
  const [overrideReason, setOverrideReason] = useState("");
  const [comments, setComments] = useState("");
  const [error, setError] = useState("");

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
    const res = await fetch("/api/loantrack/v1/annotations", { signal });
    if (res.ok) {
      const json = await res.json();
      setAnnotations(json.annotations || []);
    }
  }, [router]);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal).catch((err) => {
      if (err?.name !== "AbortError") {
        // Ignore aborted fetches
      }
    });
    return () => controller.abort();
  }, [load]);

  async function createAnnotation(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    const res = await fetch("/api/loantrack/v1/annotations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        assessment_id: "MANUAL-PILOT",
        document_id: "PILOT-DOC",
        purchase_description: desc,
        predicted_category: predCat,
        human_category: humanCat,
        human_cls_status: clsStatus,
        predicted_matching_status: predMatch,
        human_matching_status: humanMatch,
        override_reason: overrideReason || null,
        reviewer_comments: comments || null,
        reviewer_id: user?.userId || "OFF-101",
        is_synthetic_demo: true,
      }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      setError(err.detail || err.error || "Failed to save annotation.");
      return;
    }
    setDesc("");
    setOverrideReason("");
    setComments("");
    await load();
  }

  async function submitSecondReview(annId: string, cat: string, mat: string) {
    await fetch(`/api/loantrack/v1/annotations/${annId}/second-review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        second_reviewer_id: user?.userId || "OFF-102",
        second_human_category: cat,
        second_human_matching_status: mat,
      }),
    });
    await load();
  }

  async function submitAdjudication(annId: string, cat: string, mat: string) {
    await fetch(`/api/loantrack/v1/annotations/${annId}/adjudicate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        adjudicator_id: user?.userId || "ADJ-201",
        adjudicated_category: cat,
        adjudicated_matching_status: mat,
        adjudication_notes: "Adjudicated in gold dataset review.",
      }),
    });
    await load();
  }

  return (
    <div className="min-h-screen bg-[#f4f6f9] flex flex-col">
      <Navbar user={user} />
      <main id="main-content" className="max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6 flex-1">
        <div className="bg-white border border-slate-400 shadow-xs">
          <div className="bg-[#003366] text-white px-4 py-2.5 flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-amber-300">
                {t("qaBadge")}
              </div>
              <h1 className="text-lg sm:text-xl font-bold">{t("annotationsTitle")}</h1>
            </div>
            <div className="flex gap-2">
              <a
                href="/api/loantrack/v1/annotations/export?fmt=csv"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 border border-slate-300 bg-white hover:bg-slate-100 text-xs font-semibold text-slate-900"
              >
                <Download className="w-3.5 h-3.5" aria-hidden="true" /> {t("exportCsv")}
              </a>
              <a
                href="/api/loantrack/v1/annotations/export?fmt=json"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-[#7F1D1D] hover:bg-[#991b1b] text-xs font-semibold text-white border border-amber-300/40"
              >
                <Download className="w-3.5 h-3.5" aria-hidden="true" /> {t("exportJson")}
              </a>
            </div>
          </div>
          <div className="px-4 py-2.5 bg-slate-50 text-xs sm:text-sm text-slate-700 border-t border-slate-300">
            {t("annotationsSub")}
          </div>
        </div>

        <section className="bg-white border border-slate-400 shadow-xs">
          <div className="bg-slate-200 border-b border-slate-300 px-4 py-2.5">
            <h2 className="text-sm font-bold text-[#003366]">{t("createAnnotationHeading")}</h2>
          </div>
          <div className="p-5">
          <form onSubmit={createAnnotation} className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
            <div className="sm:col-span-2 lg:col-span-3">
              <label htmlFor="ann-desc" className="block font-medium text-slate-700 mb-1">{t("purchaseDescLabel")}</label>
              <input id="ann-desc" value={desc} onChange={(e) => setDesc(e.target.value)} required className="w-full border border-slate-300 px-3 py-2 text-sm bg-white" />
            </div>
            <div>
              <label htmlFor="ann-hcat" className="block font-medium text-slate-700 mb-1">{t("humanCategoryLabel")}</label>
              <select id="ann-hcat" value={humanCat} onChange={(e) => setHumanCat(e.target.value)} className="w-full border border-slate-300 px-2.5 py-2 bg-white">
                {CATEGORIES.map((c) => <option key={c} value={c}>{formatEnumLabel(c, lang)}</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="ann-cstatus" className="block font-medium text-slate-700 mb-1">{t("categoryReviewActionLabel")}</label>
              <select id="ann-cstatus" value={clsStatus} onChange={(e) => setClsStatus(e.target.value)} className="w-full border border-slate-300 px-2.5 py-2 bg-white">
                <option value="CONFIRMED">CONFIRMED</option>
                <option value="OVERRIDDEN">OVERRIDDEN</option>
                <option value="AMBIGUOUS">AMBIGUOUS</option>
                <option value="INSUFFICIENT_INFORMATION">INSUFFICIENT_INFORMATION</option>
              </select>
            </div>
            <div>
              <label htmlFor="ann-hmatch" className="block font-medium text-slate-700 mb-1">{t("humanMatchingDecisionLabel")}</label>
              <select id="ann-hmatch" value={humanMatch} onChange={(e) => setHumanMatch(e.target.value)} className="w-full border border-slate-300 px-2.5 py-2 bg-white">
                {MATCH_STATUSES.map((m) => <option key={m} value={m}>{formatEnumLabel(m, lang)}</option>)}
              </select>
            </div>
            <div className="sm:col-span-2">
              <label htmlFor="ann-reason" className="block font-medium text-slate-700 mb-1">{t("overrideReasonLabel")}</label>
              <input id="ann-reason" value={overrideReason} onChange={(e) => setOverrideReason(e.target.value)} className="w-full border border-slate-300 px-3 py-2 bg-white" />
            </div>
            <div>
              <label htmlFor="ann-comm" className="block font-medium text-slate-700 mb-1">{t("reviewerCommentsLabel")}</label>
              <input id="ann-comm" value={comments} onChange={(e) => setComments(e.target.value)} className="w-full border border-slate-300 px-3 py-2 bg-white" />
            </div>
            {error && <div className="sm:col-span-3 text-red-700 bg-red-50 border border-red-200 rounded p-2">{error}</div>}
            <div className="sm:col-span-3">
              <button type="submit" className="px-4 py-2 bg-[#138808] hover:bg-[#0f6d06] text-white rounded text-sm font-semibold transition">
                {t("saveAnnotationBtn")}
              </button>
            </div>
          </form>
          </div>
        </section>

        <section className="bg-white border border-slate-400 shadow-xs">
          <div className="bg-[#003366] text-white px-4 py-2.5">
            <h2 className="text-sm font-bold">{t("annotationRecordsHeading")} ({annotations.length})</h2>
          </div>
          <div className="p-5 space-y-3">
          {annotations.length === 0 ? (
            <p className="text-xs text-slate-600">{t("noAnnotationsYet")}</p>
          ) : (
            <div className="space-y-3">
              {annotations.map((a) => (
                <div key={a.annotation_id} className="border border-slate-200 rounded p-3.5 text-xs space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-semibold text-slate-900">
                      {a.purchase_description} <span className="text-slate-500 font-normal">({a.annotation_id})</span>
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {a.is_synthetic_demo && <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-950">SYNTHETIC DEMO</span>}
                      {a.disagreement_flag && (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-red-100 text-red-900">
                          <AlertTriangle className="w-3 h-3" aria-hidden="true" /> Disagreement
                        </span>
                      )}
                      <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-800">{a.adjudication_status}</span>
                    </div>
                  </div>
                  <div className="text-slate-600">
                    Model: {formatEnumLabel(a.predicted_category, lang)} / {formatEnumLabel(a.predicted_matching_status, lang)} | Human ({a.reviewer_id}):{" "}
                    <span className="font-medium text-slate-900">{formatEnumLabel(a.human_category, lang)} / {formatEnumLabel(a.human_matching_status, lang)}</span> ({a.human_cls_status})
                  </div>
                  <div className="flex flex-wrap gap-2 pt-1">
                    {!a.second_reviewer_id && (
                      <button
                        type="button"
                        onClick={() => submitSecondReview(a.annotation_id, a.human_category, a.human_matching_status)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-slate-300 hover:bg-slate-100"
                      >
                        <Check className="w-3 h-3" aria-hidden="true" /> {t("confirm2ndReviewBtn")}
                      </button>
                    )}
                    {user?.role === "ADJUDICATOR" && a.adjudication_status !== "ADJUDICATED" && (
                      <button
                        type="button"
                        onClick={() => submitAdjudication(a.annotation_id, a.human_category, a.human_matching_status)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 bg-[#003366] text-white hover:bg-[#002244]"
                      >
                        <Scale className="w-3 h-3" aria-hidden="true" /> {t("adjudicateBtn")}
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
          </div>
        </section>
      </main>
      <GovFooter />
    </div>
  );
}
