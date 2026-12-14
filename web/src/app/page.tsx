"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { UserCheck, Building2, Scale, Lock, FileText, CheckCircle2, ClipboardCheck } from "lucide-react";
import { GovFooter, GovMasthead, GovNoticeStrip, GovUtilityStrip } from "@/components/GovShell";
import { useLanguage } from "@/lib/i18n";

export default function LoginPage() {
  const router = useRouter();
  const { t } = useLanguage();
  const [userId, setUserId] = useState("OFF-101");
  const [password, setPassword] = useState("demo-official-password");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function signIn(id: string, pw: string) {
    setError("");
    setLoading(true);
    try {
      const res = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ userId: id, password: pw }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.error || "Sign-in failed.");
        return;
      }
      if (data.user.role === "BENEFICIARY") {
        router.push("/beneficiary");
      } else {
        router.push("/official");
      }
      router.refresh();
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex flex-col bg-[#f1f5f9]">
      <header>
        <GovUtilityStrip />
        <GovMasthead />
        <nav aria-label="Portal navigation" className="bg-[#003366] text-white border-b-2 border-[#D97706]">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-wrap items-center justify-between text-xs sm:text-sm">
            <div className="flex items-center">
              <span className="px-4 py-2.5 bg-[#002244] text-[#FBBF24] font-semibold border-r border-blue-900/60">
                Portal Home
              </span>
              <a href="#process-section" className="px-4 py-2.5 hover:bg-[#004080] border-r border-blue-900/60">
                Verification Process
              </a>
              <a href="#login-panel" className="px-4 py-2.5 hover:bg-[#004080] border-r border-blue-900/60">
                Official &amp; Beneficiary Login
              </a>
            </div>
            <div className="hidden sm:block text-[11px] text-slate-200 py-2">
              Session Auth &amp; Server Proxy Active
            </div>
          </div>
        </nav>
        <GovNoticeStrip notice="SYNTHETIC DEMO DATA — NOT REAL BENEFICIARY RECORDS. Final verification decisions always remain with authorised human officials." />
      </header>

      <main id="main-content" className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="grid lg:grid-cols-12 gap-6 items-start">
          {/* Left 7 Cols: Official Government Portal Info & Workflow */}
          <div className="lg:col-span-7 space-y-5">
            <section className="bg-white border border-slate-300 shadow-xs">
              <div className="bg-[#003366] text-white px-4 py-2.5 text-sm font-bold flex items-center justify-between">
                <span>{t("loginTitle")}</span>
                <span className="text-[11px] font-normal text-[#FBBF24]">e-Governance Portal</span>
              </div>
              <div className="p-5 space-y-4">
                <p className="text-sm text-slate-700 leading-relaxed">
                  {t("loginSubtitle")}
                </p>

                <div id="process-section" className="border border-slate-300 bg-slate-50">
                  <div className="bg-slate-200/80 px-3.5 py-2 text-xs font-bold text-[#003366] uppercase tracking-wide border-b border-slate-300">
                    End-to-End Loan Utilisation Verification Workflow
                  </div>
                  <div className="divide-y divide-slate-200 text-xs">
                    <div className="p-3.5 flex items-start gap-3">
                      <span className="w-6 h-6 rounded-xs bg-[#003366] text-white font-bold flex items-center justify-center shrink-0">1</span>
                      <div>
                        <div className="font-bold text-slate-900 flex items-center gap-1.5">
                          <FileText className="w-3.5 h-3.5 text-[#003366]" aria-hidden="true" />
                          <span>Online Bill &amp; Invoice Submission (Beneficiary)</span>
                        </div>
                        <p className="text-slate-600 mt-0.5">
                          Beneficiaries upload purchase bills (JPG, PNG, PDF). ML extracts vendor, GSTIN, invoice totals, and line items.
                        </p>
                      </div>
                    </div>
                    <div className="p-3.5 flex items-start gap-3">
                      <span className="w-6 h-6 rounded-xs bg-[#003366] text-white font-bold flex items-center justify-center shrink-0">2</span>
                      <div>
                        <div className="font-bold text-slate-900 flex items-center gap-1.5">
                          <CheckCircle2 className="w-3.5 h-3.5 text-[#138808]" aria-hidden="true" />
                          <span>Approved Plan Comparison &amp; Anomaly Triage</span>
                        </div>
                        <p className="text-slate-600 mt-0.5">
                          Items are classified against the sanctioned business plan and checked for potential duplicate bills or purpose mismatches.
                        </p>
                      </div>
                    </div>
                    <div className="p-3.5 flex items-start gap-3">
                      <span className="w-6 h-6 rounded-xs bg-[#7F1D1D] text-white font-bold flex items-center justify-center shrink-0">3</span>
                      <div>
                        <div className="font-bold text-slate-900 flex items-center gap-1.5">
                          <ClipboardCheck className="w-3.5 h-3.5 text-[#7F1D1D]" aria-hidden="true" />
                          <span>Centralised Official Review &amp; Physical Inspection Escalation</span>
                        </div>
                        <p className="text-slate-600 mt-0.5">
                          Authorised officials review evidence side-by-side, record final decisions, or escalate flagged cases for physical field inspection.
                        </p>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="bg-blue-50 border border-blue-200 p-3 text-xs text-slate-700">
                  <strong className="text-[#003366]">Transparency Notice:</strong> Machine extraction and priority flags assist officer triage only. Final verification decisions always remain with authorised human officials.
                </div>
              </div>
            </section>
          </div>

          {/* Right 5 Cols: Official Government Login Box */}
          <div id="login-panel" className="lg:col-span-5 bg-white border border-slate-300 shadow-xs">
            <div className="bg-[#7F1D1D] text-white px-4 py-2.5 text-sm font-bold flex items-center gap-2">
              <Lock className="w-4 h-4 text-[#FBBF24]" aria-hidden="true" />
              <span>{t("signInHeading")}</span>
            </div>

            <div className="p-5 space-y-4">
              <p className="text-xs text-slate-600">{t("signInSub")}</p>

              {/* Quick Demo Role Access */}
              <div className="space-y-2">
                <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
                  Quick Role Access (Demo Environment)
                </div>
                <button
                  type="button"
                  onClick={() => signIn("DEMO-BEN-001", "demo-ben-password")}
                  className="w-full flex items-center gap-3 p-2.5 text-left border border-slate-300 bg-slate-50 hover:bg-emerald-50 hover:border-[#138808] transition"
                >
                  <UserCheck className="w-4 h-4 text-[#138808] shrink-0" aria-hidden="true" />
                  <div>
                    <div className="text-xs font-bold text-slate-900">Beneficiary Portal (DEMO-BEN-001)</div>
                    <div className="text-[11px] text-slate-600">Upload invoices &amp; respond to document requests</div>
                  </div>
                </button>
                <button
                  type="button"
                  onClick={() => signIn("OFF-101", "demo-official-password")}
                  className="w-full flex items-center gap-3 p-2.5 text-left border border-slate-300 bg-slate-50 hover:bg-blue-50 hover:border-[#003366] transition"
                >
                  <Building2 className="w-4 h-4 text-[#003366] shrink-0" aria-hidden="true" />
                  <div>
                    <div className="text-xs font-bold text-slate-900">Verification Official (OFF-101)</div>
                    <div className="text-[11px] text-slate-600">Review queue, side-by-side verification &amp; escalation</div>
                  </div>
                </button>
                <button
                  type="button"
                  onClick={() => signIn("ADJ-201", "demo-adjudicator-password")}
                  className="w-full flex items-center gap-3 p-2.5 text-left border border-slate-300 bg-slate-50 hover:bg-amber-50 hover:border-[#B45309] transition"
                >
                  <Scale className="w-4 h-4 text-[#B45309] shrink-0" aria-hidden="true" />
                  <div>
                    <div className="text-xs font-bold text-slate-900">Senior Adjudicator (ADJ-201)</div>
                    <div className="text-[11px] text-slate-600">Gold annotation queue, disagreement resolution &amp; export</div>
                  </div>
                </button>
              </div>

              {/* Standard Credential Form */}
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  signIn(userId, password);
                }}
                className="space-y-3 border-t border-slate-300 pt-4"
              >
                <div>
                  <label htmlFor="userId" className="block text-xs font-bold text-slate-700 mb-1">
                    User Reference ID
                  </label>
                  <input
                    id="userId"
                    value={userId}
                    onChange={(e) => setUserId(e.target.value)}
                    className="w-full px-3 py-2 text-sm border border-slate-400 bg-white focus:outline-none focus:ring-2 focus:ring-[#003366]"
                    required
                  />
                </div>
                <div>
                  <label htmlFor="password" className="block text-xs font-bold text-slate-700 mb-1">
                    Password
                  </label>
                  <input
                    id="password"
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full px-3 py-2 text-sm border border-slate-400 bg-white focus:outline-none focus:ring-2 focus:ring-[#003366]"
                    required
                  />
                </div>
                {error && (
                  <p role="alert" className="text-xs text-red-800 bg-red-50 border border-red-300 px-3 py-2">
                    {error}
                  </p>
                )}
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-2.5 px-4 bg-[#003366] hover:bg-[#002244] text-white text-sm font-bold disabled:opacity-50 transition"
                >
                  {loading ? t("signingIn") : t("signInBtn")}
                </button>
              </form>
            </div>
          </div>
        </div>
      </main>

      <GovFooter />
    </div>
  );
}
