"use client";

import React from "react";
import { useLanguage } from "@/lib/i18n";

export function TricolourBar() {
  return (
    <div className="gov-tricolour-strip" aria-hidden="true">
      <div className="bg-[#FF9933]" />
      <div className="bg-white border-y border-slate-200" />
      <div className="bg-[#138808]" />
    </div>
  );
}

/**
 * Tamil Nadu Government Gopuram-inspired official portal seal.
 */
export function GovEmblem({ className = "w-10 h-10" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 48 48"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <circle cx="24" cy="24" r="22" fill="#071930" stroke="#D97706" strokeWidth="2" />
      <circle cx="24" cy="24" r="18.5" stroke="#FF9933" strokeWidth="0.75" strokeDasharray="2 2" />
      <path d="M22 9H26L27 12H21L22 9Z" fill="#FBBF24" />
      <path d="M19 13H29L30 17H18L19 13Z" fill="#F59E0B" />
      <path d="M16 18H32L33.5 23H14.5L16 18Z" fill="#D97706" />
      <path d="M13 24H35L36.5 31H11.5L13 24Z" fill="#FFFFFF" />
      <rect x="21" y="25" width="6" height="6" rx="1" fill="#7F1D1D" />
      <rect x="10" y="32" width="28" height="3" rx="0.5" fill="#138808" />
      <rect x="13" y="36" width="22" height="1.5" rx="0.5" fill="#FF9933" />
    </svg>
  );
}

export function GovUtilityStrip({ demoNotice }: { demoNotice?: string }) {
  const { lang, setLang, t } = useLanguage();

  return (
    <>
      <TricolourBar />
      <div className="bg-[#071930] text-slate-200 text-[11px] border-b border-slate-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-1.5 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 font-medium tracking-wide">
            <span className="text-[#FBBF24] font-semibold">தமிழ்நாடு அரசு</span>
            <span className="text-slate-500">|</span>
            <span>{t("govStrip")}</span>
          </div>
          <div className="flex items-center gap-3 text-slate-300">
            <a
              href="#main-content"
              className="underline decoration-slate-500 hover:text-white focus:outline-none focus:ring-1 focus:ring-[#FBBF24] rounded px-1"
            >
              {t("skipToMain")}
            </a>
            <span className="text-slate-600 hidden sm:inline">|</span>
            <div className="inline-flex items-center rounded border border-slate-600 overflow-hidden" role="group" aria-label="Language toggle">
              <button
                type="button"
                onClick={() => setLang("en")}
                aria-pressed={lang === "en"}
                className={`px-2 py-0.5 text-[10px] font-semibold transition ${
                  lang === "en" ? "bg-[#FBBF24] text-[#071930]" : "bg-transparent text-slate-300 hover:text-white"
                }`}
              >
                EN
              </button>
              <button
                type="button"
                onClick={() => setLang("ta")}
                aria-pressed={lang === "ta"}
                className={`px-2 py-0.5 text-[10px] font-semibold transition ${
                  lang === "ta" ? "bg-[#FBBF24] text-[#071930]" : "bg-transparent text-slate-300 hover:text-white"
                }`}
              >
                தமிழ்
              </button>
            </div>
            <span className="text-slate-600 hidden sm:inline">|</span>
            <span className="hidden sm:inline">{t("humanControlled")}</span>
          </div>
        </div>
      </div>
      <div className="bg-amber-50 text-amber-950 text-xs font-medium px-4 py-1.5 text-center border-b border-amber-300">
        {demoNotice ||
          "SYNTHETIC DEMO DATA — NOT REAL BENEFICIARY RECORDS. No government department endorsement or integration is implied."}
      </div>
    </>
  );
}

export function GovFooter() {
  return (
    <footer className="mt-auto bg-[#071930] text-slate-300 border-t-4 border-[#7f1d1d] text-xs">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
        <div>
          <div className="font-semibold text-white">
            LoanTrack — தமிழ்நாடு கடன் பயன்பாடு சரிபார்ப்பு தளம் (Tamil Nadu Loan-Utilisation Portal)
          </div>
          <div className="text-slate-400 mt-0.5">
            Online bill upload, ML extraction &amp; plan comparison, centralised official review, and physical inspection escalation.
          </div>
        </div>
        <div className="text-slate-400 sm:text-right">
          <div>Final decisions always remain with authorised human officials.</div>
          <div className="text-[11px] text-amber-300/90 mt-0.5">
            Demo Environment • Synthetic Beneficiary &amp; Invoice Records Only
          </div>
        </div>
      </div>
    </footer>
  );
}
