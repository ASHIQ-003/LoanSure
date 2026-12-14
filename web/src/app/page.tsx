"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { UserCheck, Building2, Scale, Lock, FileText, CheckCircle2, ClipboardCheck } from "lucide-react";
import { GovFooter, GovMasthead, GovNoticeStrip, GovUtilityStrip } from "@/components/GovShell";
import { useLanguage } from "@/lib/i18n";

export default function LoginPage() {
  const router = useRouter();
  const { t } = useLanguage();
  const [loginTab, setLoginTab] = useState<"DEPARTMENTAL" | "BENEFICIARY">("DEPARTMENTAL");
  const [deptRole, setDeptRole] = useState<"OFFICIAL" | "ADJUDICATOR" | "FIELD_INSPECTOR">("OFFICIAL");
  const [userId, setUserId] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function switchTab(tab: "DEPARTMENTAL" | "BENEFICIARY") {
    setLoginTab(tab);
    setError("");
    setUserId("");
    setPassword("");
  }

  function switchDeptRole(role: "OFFICIAL" | "ADJUDICATOR" | "FIELD_INSPECTOR") {
    setDeptRole(role);
    setError("");
    setUserId("");
    setPassword("");
  }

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
    <div className="min-h-screen flex flex-col bg-[#f5f7fa]">
      <header>
        <GovUtilityStrip />
        <GovMasthead />
        <nav aria-label="Portal navigation" className="bg-[#003366] text-white border-b-2 border-[#b45309]">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-wrap items-center justify-between text-sm">
            <div className="flex flex-wrap items-center">
              <span className="px-4 py-2.5 bg-[#002244] text-amber-300 font-semibold border-r border-blue-900/60">
                {t("navHome")}
              </span>
              <a href="#process-section" className="px-4 py-2.5 hover:bg-[#004080] border-r border-blue-900/60 focus-visible:outline-2 focus-visible:outline-amber-300">
                {t("navProcess")}
              </a>
              <a href="#login-panel" className="px-4 py-2.5 hover:bg-[#004080] border-r border-blue-900/60 focus-visible:outline-2 focus-visible:outline-amber-300">
                {t("navLogin")}
              </a>
              <a href="#demo-access" className="px-4 py-2.5 hover:bg-[#004080] border-r border-blue-900/60 focus-visible:outline-2 focus-visible:outline-amber-300">
                {t("navDemo")}
              </a>
            </div>
          </div>
        </nav>
        <GovNoticeStrip />
      </header>

      <main id="main-content" className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6">
        <div className="grid lg:grid-cols-12 gap-6 items-start">
          {/* Left 7 Cols: Service Overview & 3-Step Workflow */}
          <div className="lg:col-span-7 space-y-5">
            <section className="bg-white border border-slate-400">
              <div className="bg-[#003366] text-white px-4 py-3 text-base font-bold">
                {t("loginTitle")}
              </div>
              <div className="p-5 space-y-4">
                <p className="text-sm text-slate-800 leading-relaxed">{t("loginSubtitle")}</p>

                <div id="process-section" className="border border-slate-300 bg-slate-50">
                  <div className="bg-slate-200 px-4 py-2.5 text-xs font-bold text-[#003366] uppercase tracking-wide border-b border-slate-300">
                    {t("workflowHeading")}
                  </div>
                  <div className="divide-y divide-slate-200 text-sm">
                    <div className="p-4 flex items-start gap-3">
                      <span className="w-7 h-7 bg-[#003366] text-white text-xs font-bold flex items-center justify-center shrink-0">1</span>
                      <div>
                        <div className="font-bold text-slate-900 flex items-center gap-1.5">
                          <FileText className="w-4 h-4 text-[#003366]" aria-hidden="true" />
                          <span>{t("step1Title")}</span>
                        </div>
                        <p className="text-xs sm:text-sm text-slate-700 mt-1">{t("step1Desc")}</p>
                      </div>
                    </div>
                    <div className="p-4 flex items-start gap-3">
                      <span className="w-7 h-7 bg-[#003366] text-white text-xs font-bold flex items-center justify-center shrink-0">2</span>
                      <div>
                        <div className="font-bold text-slate-900 flex items-center gap-1.5">
                          <CheckCircle2 className="w-4 h-4 text-[#138808]" aria-hidden="true" />
                          <span>{t("step2Title")}</span>
                        </div>
                        <p className="text-xs sm:text-sm text-slate-700 mt-1">{t("step2Desc")}</p>
                      </div>
                    </div>
                    <div className="p-4 flex items-start gap-3">
                      <span className="w-7 h-7 bg-[#7F1D1D] text-white text-xs font-bold flex items-center justify-center shrink-0">3</span>
                      <div>
                        <div className="font-bold text-slate-900 flex items-center gap-1.5">
                          <ClipboardCheck className="w-4 h-4 text-[#7F1D1D]" aria-hidden="true" />
                          <span>{t("step3Title")}</span>
                        </div>
                        <p className="text-xs sm:text-sm text-slate-700 mt-1">{t("step3Desc")}</p>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="bg-slate-50 border border-slate-300 border-l-4 border-l-[#003366] p-3.5 text-xs sm:text-sm text-slate-800">
                  <strong className="text-[#003366]">{t("transparencyNoticeTitle")}</strong>{" "}
                  {t("transparencyNoticeBody")}
                </div>
              </div>
            </section>
          </div>

          {/* Right 5 Cols: Prominent Beneficiary & Departmental Officer Sign-In */}
          <div id="login-panel" className="lg:col-span-5 bg-white border border-slate-400">
            <div className="bg-[#003366] text-white px-4 py-3 text-base font-bold flex items-center gap-2">
              <Lock className="w-4 h-4 text-amber-300" aria-hidden="true" />
              <span>{t("signInHeading")}</span>
            </div>

            <div className="grid grid-cols-2 border-b-2 border-slate-300 text-sm font-bold" role="tablist" aria-label="Login access type">
              <button
                type="button"
                role="tab"
                aria-selected={loginTab === "BENEFICIARY"}
                onClick={() => switchTab("BENEFICIARY")}
                className={`py-3.5 px-3 flex items-center justify-center gap-2 border-r border-slate-300 transition focus-visible:outline-2 focus-visible:outline-[#003366] ${
                  loginTab === "BENEFICIARY"
                    ? "bg-[#ecfdf5] text-[#065f46] border-b-4 border-b-[#138808]"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                }`}
              >
                <UserCheck className="w-4 h-4 shrink-0" aria-hidden="true" />
                <span>{t("tabBeneficiary")}</span>
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={loginTab === "DEPARTMENTAL"}
                onClick={() => switchTab("DEPARTMENTAL")}
                className={`py-3.5 px-3 flex items-center justify-center gap-2 transition focus-visible:outline-2 focus-visible:outline-[#003366] ${
                  loginTab === "DEPARTMENTAL"
                    ? "bg-[#eff6ff] text-[#003366] border-b-4 border-b-[#003366]"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                }`}
              >
                <Building2 className="w-4 h-4 shrink-0" aria-hidden="true" />
                <span>{t("tabDepartmental")}</span>
              </button>
            </div>

            <div className="p-5 space-y-4">
              <p className="text-xs sm:text-sm text-slate-700">
                {loginTab === "BENEFICIARY" ? t("beneficiaryLoginHint") : t("departmentalLoginHint")}
              </p>

              {loginTab === "DEPARTMENTAL" && (
                <div>
                  <label htmlFor="dept-role" className="block text-xs sm:text-sm font-bold text-slate-800 mb-1">
                    Departmental Role
                  </label>
                  <select
                    id="dept-role"
                    value={deptRole}
                    onChange={(e) => switchDeptRole(e.target.value as "OFFICIAL" | "ADJUDICATOR" | "FIELD_INSPECTOR")}
                    className="w-full px-3 py-2 text-sm border border-slate-400 bg-white focus:outline-none focus:ring-2 focus:ring-[#003366]"
                  >
                    <option value="OFFICIAL">Verification Official</option>
                    <option value="ADJUDICATOR">Senior Adjudicator</option>
                    <option value="FIELD_INSPECTOR">Field Inspector</option>
                  </select>
                </div>
              )}

              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  signIn(userId, password);
                }}
                className="space-y-3.5"
              >
                <div>
                  <label htmlFor="userId" className="block text-xs sm:text-sm font-bold text-slate-800 mb-1">
                    {t("userIdLabel")}
                  </label>
                  <input
                    id="userId"
                    value={userId}
                    onChange={(e) => setUserId(e.target.value)}
                    placeholder={
                      loginTab === "BENEFICIARY"
                        ? "Enter Beneficiary Reference ID"
                        : deptRole === "ADJUDICATOR"
                          ? "Enter Adjudicator ID"
                          : "Enter Official Reference ID"
                    }
                    className="w-full px-3 py-2 text-sm border border-slate-400 bg-white focus:outline-none focus:ring-2 focus:ring-[#003366]"
                    required
                  />
                </div>
                <div>
                  <label htmlFor="password" className="block text-xs sm:text-sm font-bold text-slate-800 mb-1">
                    {t("passwordLabel")}
                  </label>
                  <input
                    id="password"
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter Password"
                    className="w-full px-3 py-2 text-sm border border-slate-400 bg-white focus:outline-none focus:ring-2 focus:ring-[#003366]"
                    required
                  />
                </div>
                {error && (
                  <p role="alert" className="text-xs sm:text-sm text-red-800 bg-red-50 border border-red-300 px-3 py-2">
                    {error}
                  </p>
                )}
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-2.5 px-4 bg-[#003366] hover:bg-[#002244] text-white text-sm font-bold disabled:opacity-50 transition focus-visible:outline-2 focus-visible:outline-amber-400"
                >
                  {loading ? t("signingIn") : t("signInBtn")}
                </button>
              </form>
            </div>
          </div>
        </div>

        {/* Separate Clearly-Labelled Hackathon Demo Access Section */}
        <section id="demo-access" aria-labelledby="demo-access-heading" className="bg-white border border-slate-400">
          <div className="bg-slate-100 border-b border-slate-300 px-4 py-3 flex flex-wrap items-center justify-between gap-2">
            <h2 id="demo-access-heading" className="text-xs sm:text-sm font-bold text-[#7F1D1D] uppercase tracking-wide">
              {t("demoSectionHeading")}
            </h2>
            <span className="text-xs text-slate-700">{t("demoSectionSub")}</span>
          </div>
          <div className="p-4 grid sm:grid-cols-3 gap-3">
            <button
              type="button"
              onClick={() => signIn("DEMO-BEN-001", "demo-ben-password")}
              className="flex items-start gap-3 p-3.5 text-left border border-slate-300 bg-slate-50 hover:bg-emerald-50 hover:border-[#138808] transition focus-visible:outline-2 focus-visible:outline-[#138808]"
            >
              <UserCheck className="w-5 h-5 text-[#138808] shrink-0 mt-0.5" aria-hidden="true" />
              <div>
                <div className="text-xs sm:text-sm font-bold text-slate-900">{t("demoBenTitle")}</div>
                <div className="text-xs text-slate-700 mt-0.5">{t("demoBenDesc")}</div>
              </div>
            </button>
            <button
              type="button"
              onClick={() => signIn("OFF-101", "demo-official-password")}
              className="flex items-start gap-3 p-3.5 text-left border border-slate-300 bg-slate-50 hover:bg-blue-50 hover:border-[#003366] transition focus-visible:outline-2 focus-visible:outline-[#003366]"
            >
              <Building2 className="w-5 h-5 text-[#003366] shrink-0 mt-0.5" aria-hidden="true" />
              <div>
                <div className="text-xs sm:text-sm font-bold text-slate-900">{t("demoOffTitle")}</div>
                <div className="text-xs text-slate-700 mt-0.5">{t("demoOffDesc")}</div>
              </div>
            </button>
            <button
              type="button"
              onClick={() => signIn("ADJ-201", "demo-adjudicator-password")}
              className="flex items-start gap-3 p-3.5 text-left border border-slate-300 bg-slate-50 hover:bg-amber-50 hover:border-[#b45309] transition focus-visible:outline-2 focus-visible:outline-[#b45309]"
            >
              <Scale className="w-5 h-5 text-[#b45309] shrink-0 mt-0.5" aria-hidden="true" />
              <div>
                <div className="text-xs sm:text-sm font-bold text-slate-900">{t("demoAdjTitle")}</div>
                <div className="text-xs text-slate-700 mt-0.5">{t("demoAdjDesc")}</div>
              </div>
            </button>
          </div>
        </section>
      </main>

      <GovFooter />
    </div>
  );
}
