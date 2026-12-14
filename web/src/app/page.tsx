"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { UserCheck, Building2, Scale, FileScan, ShieldAlert, CheckSquare } from "lucide-react";
import { GovEmblem, GovFooter, GovUtilityStrip } from "@/components/GovShell";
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
    <div className="min-h-screen flex flex-col bg-[#f4f6f9]">
      <GovUtilityStrip demoNotice="SYNTHETIC DEMO DATA — NOT REAL BENEFICIARY RECORDS. Final verification decisions always remain with authorised human officials." />

      <main id="main-content" className="flex-1 flex items-center justify-center p-4 sm:p-8">
        <div className="w-full max-w-5xl grid md:grid-cols-12 bg-white border border-slate-300 rounded-md shadow-sm overflow-hidden">
          <div className="md:col-span-7 bg-[#0b2545] text-white p-6 sm:p-8 flex flex-col justify-between border-b-4 md:border-b-0 md:border-r-4 border-[#7f1d1d]">
            <div>
              <div className="flex items-center gap-3.5 pb-5 border-b border-slate-700/80 mb-5">
                <GovEmblem className="w-12 h-12 shrink-0" />
                <div>
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-[#FBBF24]">
                    தமிழ்நாடு அரசு • Government of Tamil Nadu (Demo)
                  </div>
                  <div className="text-xl font-bold tracking-tight text-white">
                    LoanTrack Portal
                  </div>
                  <div className="text-xs text-slate-300">
                    கடன் பயன்பாடு சரிபார்ப்பு மற்றும் சான்று மேலாண்மை தளம்
                  </div>
                </div>
              </div>

              <h1 className="text-xl sm:text-2xl font-bold tracking-tight mb-3 text-white">
                {t("loginTitle")}
              </h1>
              <p className="text-sm text-slate-200 leading-relaxed mb-6">
                {t("loginSubtitle")}
              </p>

              <div className="space-y-3">
                <div className="flex items-start gap-3 bg-[#071930]/80 border border-slate-700 rounded p-3">
                  <FileScan className="w-5 h-5 text-[#FF9933] shrink-0 mt-0.5" aria-hidden="true" />
                  <div>
                    <div className="text-xs font-semibold text-white">Online Bill Upload &amp; ML Extraction</div>
                    <div className="text-xs text-slate-300">
                      Extracts vendor, invoice totals, and line items automatically from uploaded receipts.
                    </div>
                  </div>
                </div>
                <div className="flex items-start gap-3 bg-[#071930]/80 border border-slate-700 rounded p-3">
                  <ShieldAlert className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" aria-hidden="true" />
                  <div>
                    <div className="text-xs font-semibold text-white">Approved Plan Comparison &amp; Anomaly Flags</div>
                    <div className="text-xs text-slate-300">
                      Classifies items against the sanctioned business plan and flags potential duplicates or mismatches.
                    </div>
                  </div>
                </div>
                <div className="flex items-start gap-3 bg-[#071930]/80 border border-slate-700 rounded p-3">
                  <CheckSquare className="w-5 h-5 text-[#22c55e] shrink-0 mt-0.5" aria-hidden="true" />
                  <div>
                    <div className="text-xs font-semibold text-white">Centralised Official Review &amp; Escalation</div>
                    <div className="text-xs text-slate-300">
                      Officials verify evidence, request clarifications, or escalate cases for physical field inspection.
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <div className="mt-6 pt-4 border-t border-slate-700/80 text-[11px] text-slate-400">
              Server-side session authentication &amp; API proxy enabled. Automated analysis assists prioritisation only; final decisions remain human-controlled.
            </div>
          </div>

          <div className="md:col-span-5 p-6 sm:p-8 flex flex-col justify-center">
            <div className="border-l-4 border-[#1e40af] pl-3 mb-5">
              <h2 className="text-lg font-bold text-slate-900">{t("signInHeading")}</h2>
              <p className="text-xs text-slate-600">{t("signInSub")}</p>
            </div>

            <div className="grid grid-cols-1 gap-2.5 mb-5">
              <button
                type="button"
                onClick={() => signIn("DEMO-BEN-001", "demo-ben-password")}
                className="flex items-center gap-3 p-3 text-left rounded border border-slate-300 hover:border-[#138808] hover:bg-emerald-50/40 transition"
              >
                <div className="p-2 rounded bg-emerald-50 border border-emerald-200">
                  <UserCheck className="w-4 h-4 text-[#138808] shrink-0" aria-hidden="true" />
                </div>
                <div>
                  <div className="text-sm font-semibold text-slate-900">Beneficiary Portal (DEMO-BEN-001)</div>
                  <div className="text-xs text-slate-600">Upload invoices &amp; respond to document requests</div>
                </div>
              </button>
              <button
                type="button"
                onClick={() => signIn("OFF-101", "demo-official-password")}
                className="flex items-center gap-3 p-3 text-left rounded border border-slate-300 hover:border-[#1e40af] hover:bg-blue-50/40 transition"
              >
                <div className="p-2 rounded bg-blue-50 border border-blue-200">
                  <Building2 className="w-4 h-4 text-[#0b2545] shrink-0" aria-hidden="true" />
                </div>
                <div>
                  <div className="text-sm font-semibold text-slate-900">Verification Official (OFF-101)</div>
                  <div className="text-xs text-slate-600">Review queue, side-by-side verification &amp; escalation</div>
                </div>
              </button>
              <button
                type="button"
                onClick={() => signIn("ADJ-201", "demo-adjudicator-password")}
                className="flex items-center gap-3 p-3 text-left rounded border border-slate-300 hover:border-[#FF9933] hover:bg-amber-50/40 transition"
              >
                <div className="p-2 rounded bg-amber-50 border border-amber-200">
                  <Scale className="w-4 h-4 text-amber-800 shrink-0" aria-hidden="true" />
                </div>
                <div>
                  <div className="text-sm font-semibold text-slate-900">Senior Adjudicator (ADJ-201)</div>
                  <div className="text-xs text-slate-600">Gold annotation queue, disagreement resolution &amp; export</div>
                </div>
              </button>
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                signIn(userId, password);
              }}
              className="space-y-3 border-t border-slate-200 pt-4"
            >
              <div>
                <label htmlFor="userId" className="block text-xs font-semibold text-slate-700 mb-1">
                  User Reference ID
                </label>
                <input
                  id="userId"
                  value={userId}
                  onChange={(e) => setUserId(e.target.value)}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded focus:outline-none focus:ring-2 focus:ring-[#1e40af]"
                  required
                />
              </div>
              <div>
                <label htmlFor="password" className="block text-xs font-semibold text-slate-700 mb-1">
                  Password
                </label>
                <input
                  id="password"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded focus:outline-none focus:ring-2 focus:ring-[#1e40af]"
                  required
                />
              </div>
              {error && (
                <p role="alert" className="text-xs text-red-700 bg-red-50 border border-red-200 rounded px-3 py-2">
                  {error}
                </p>
              )}
              <button
                type="submit"
                disabled={loading}
                className="w-full py-2.5 px-4 bg-[#0b2545] hover:bg-[#133560] text-white text-sm font-semibold rounded disabled:opacity-50 transition"
              >
                {loading ? t("signingIn") : t("signInBtn")}
              </button>
            </form>
          </div>
        </div>
      </main>

      <GovFooter />
    </div>
  );
}
