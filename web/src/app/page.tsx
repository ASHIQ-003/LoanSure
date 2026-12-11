"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ShieldCheck, UserCheck, Building2, Scale } from "lucide-react";

export default function LoginPage() {
  const router = useRouter();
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
    <div className="min-h-screen flex flex-col bg-slate-50">
      <div className="bg-amber-100 text-amber-950 text-xs font-medium px-4 py-1.5 text-center border-b border-amber-300">
        SYNTHETIC DEMO DATA — NOT REAL BENEFICIARY RECORDS. Final verification decisions always remain with authorised human officials.
      </div>

      <main className="flex-1 flex items-center justify-center p-4 sm:p-8">
        <div className="w-full max-w-4xl grid md:grid-cols-2 gap-6 bg-white border border-slate-200 rounded-lg shadow-sm overflow-hidden">
          <div className="bg-[#0f1e36] text-white p-6 sm:p-8 flex flex-col justify-between">
            <div>
              <div className="flex items-center gap-2.5 text-teal-400 font-semibold text-lg mb-4">
                <ShieldCheck className="w-6 h-6" aria-hidden="true" />
                <span>LoanTrack</span>
              </div>
              <h1 className="text-2xl font-bold tracking-tight mb-3">
                Loan Utilisation Tracking &amp; Verification Platform
              </h1>
              <p className="text-sm text-slate-300 leading-relaxed">
                Evidence-based post-disbursement verification for authorised lending institutions and government officials.
                Automated document analysis assists review prioritisation only; final decisions are always recorded by human reviewers.
              </p>
            </div>
            <div className="mt-8 pt-6 border-t border-slate-700 text-xs text-slate-400">
              Server-side session authentication &amp; API proxy enabled. Backend API keys are never exposed in browser code.
            </div>
          </div>

          <div className="p-6 sm:p-8">
            <h2 className="text-lg font-semibold text-slate-900 mb-1">Sign in to Portal</h2>
            <p className="text-xs text-slate-600 mb-5">Select a demo role or enter credentials.</p>

            <div className="grid grid-cols-1 gap-2 mb-5">
              <button
                type="button"
                onClick={() => signIn("DEMO-BEN-001", "demo-ben-password")}
                className="flex items-center gap-3 p-3 text-left rounded border border-slate-200 hover:border-teal-600 hover:bg-teal-50/40 transition"
              >
                <UserCheck className="w-5 h-5 text-teal-700 shrink-0" aria-hidden="true" />
                <div>
                  <div className="text-sm font-medium text-slate-900">Beneficiary Portal (DEMO-BEN-001)</div>
                  <div className="text-xs text-slate-600">Upload invoices &amp; respond to document requests</div>
                </div>
              </button>
              <button
                type="button"
                onClick={() => signIn("OFF-101", "demo-official-password")}
                className="flex items-center gap-3 p-3 text-left rounded border border-slate-200 hover:border-teal-600 hover:bg-teal-50/40 transition"
              >
                <Building2 className="w-5 h-5 text-[#0f1e36] shrink-0" aria-hidden="true" />
                <div>
                  <div className="text-sm font-medium text-slate-900">Verification Official (OFF-101)</div>
                  <div className="text-xs text-slate-600">Review queue, side-by-side verification &amp; decisions</div>
                </div>
              </button>
              <button
                type="button"
                onClick={() => signIn("ADJ-201", "demo-adjudicator-password")}
                className="flex items-center gap-3 p-3 text-left rounded border border-slate-200 hover:border-teal-600 hover:bg-teal-50/40 transition"
              >
                <Scale className="w-5 h-5 text-teal-700 shrink-0" aria-hidden="true" />
                <div>
                  <div className="text-sm font-medium text-slate-900">Senior Adjudicator (ADJ-201)</div>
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
                <label htmlFor="userId" className="block text-xs font-medium text-slate-700 mb-1">
                  User Reference ID
                </label>
                <input
                  id="userId"
                  value={userId}
                  onChange={(e) => setUserId(e.target.value)}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded focus:outline-none focus:ring-2 focus:ring-teal-600"
                  required
                />
              </div>
              <div>
                <label htmlFor="password" className="block text-xs font-medium text-slate-700 mb-1">
                  Password
                </label>
                <input
                  id="password"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded focus:outline-none focus:ring-2 focus:ring-teal-600"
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
                className="w-full py-2 px-4 bg-[#0f1e36] hover:bg-slate-800 text-white text-sm font-medium rounded disabled:opacity-50"
              >
                {loading ? "Signing in..." : "Sign in"}
              </button>
            </form>
          </div>
        </div>
      </main>
    </div>
  );
}
