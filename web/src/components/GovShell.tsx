"use client";

import React, { useEffect, useState } from "react";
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
 * Authentic Tamil Nadu Government-inspired Seal (Temple Gopuram + State Crest).
 */
export function GovEmblem({ className = "w-14 h-14" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      {/* Outer Seal Ring */}
      <circle cx="32" cy="32" r="30" fill="#FFFDF7" stroke="#B45309" strokeWidth="2.5" />
      <circle cx="32" cy="32" r="26.5" stroke="#003366" strokeWidth="1.2" strokeDasharray="2 1.5" />
      {/* Top Kalasam / Finials */}
      <circle cx="32" cy="10" r="2" fill="#B45309" />
      <path d="M27 13H37L38.5 17H25.5L27 13Z" fill="#D97706" stroke="#78350F" strokeWidth="0.6" />
      {/* Gopuram Tiers */}
      <path d="M23 18H41L43 23H21L23 18Z" fill="#B45309" stroke="#78350F" strokeWidth="0.6" />
      <path d="M19 24H45L47 30H17L19 24Z" fill="#92400E" stroke="#78350F" strokeWidth="0.6" />
      <path d="M16 31H48L50 39H14L16 31Z" fill="#003366" />
      {/* Central Gateway Arch */}
      <path d="M28 39V34C28 32.3 29.8 31 32 31C34.2 31 36 32.3 36 34V39H28Z" fill="#FFFDF7" />
      {/* Tricolour Base Ribbon */}
      <rect x="13" y="40" width="38" height="2.5" fill="#FF9933" />
      <rect x="13" y="42.5" width="38" height="2.5" fill="#FFFFFF" />
      <rect x="13" y="45" width="38" height="2.5" fill="#138808" />
      {/* Bottom Banner */}
      <path d="M16 50H48L45 54H19L16 50Z" fill="#7F1D1D" />
    </svg>
  );
}

export function GovUtilityStrip() {
  const { lang, setLang, t } = useLanguage();
  const [fontScale, setFontScale] = useState<"sm" | "md" | "lg">("md");

  useEffect(() => {
    const root = document.documentElement;
    if (fontScale === "sm") root.style.fontSize = "14px";
    else if (fontScale === "lg") root.style.fontSize = "17px";
    else root.style.fontSize = "16px";
  }, [fontScale]);

  return (
    <>
      <TricolourBar />
      <div className="bg-[#1b2a4a] text-slate-100 text-[11px] border-b border-slate-700">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-1 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 font-medium">
            <span className="text-[#FBBF24] font-semibold">தமிழ்நாடு அரசு</span>
            <span className="text-slate-400">|</span>
            <span>Government of Tamil Nadu (Demo Portal)</span>
          </div>
          <div className="flex flex-wrap items-center gap-3 text-slate-200">
            <a
              href="#main-content"
              className="hover:underline focus:outline-none focus:ring-1 focus:ring-[#FBBF24] px-1"
            >
              {t("skipToMain")}
            </a>
            <span className="text-slate-500 hidden sm:inline">|</span>
            <div className="hidden sm:inline-flex items-center gap-1" aria-label="Text size controls">
              <button
                type="button"
                onClick={() => setFontScale("sm")}
                className={`px-1.5 py-0.5 rounded-xs border border-slate-600 text-[10px] ${fontScale === "sm" ? "bg-white text-[#003366] font-bold" : "hover:bg-slate-700"}`}
                title="Decrease text size"
              >
                A-
              </button>
              <button
                type="button"
                onClick={() => setFontScale("md")}
                className={`px-1.5 py-0.5 rounded-xs border border-slate-600 text-[10px] ${fontScale === "md" ? "bg-white text-[#003366] font-bold" : "hover:bg-slate-700"}`}
                title="Normal text size"
              >
                A
              </button>
              <button
                type="button"
                onClick={() => setFontScale("lg")}
                className={`px-1.5 py-0.5 rounded-xs border border-slate-600 text-[10px] ${fontScale === "lg" ? "bg-white text-[#003366] font-bold" : "hover:bg-slate-700"}`}
                title="Increase text size"
              >
                A+
              </button>
            </div>
            <span className="text-slate-500">|</span>
            <div className="inline-flex items-center border border-slate-500 rounded-xs overflow-hidden" role="group" aria-label="Language toggle">
              <button
                type="button"
                onClick={() => setLang("en")}
                aria-pressed={lang === "en"}
                className={`px-2 py-0.5 text-[10px] font-semibold transition ${
                  lang === "en" ? "bg-[#FBBF24] text-[#071930]" : "bg-transparent text-slate-200 hover:bg-slate-700"
                }`}
              >
                English
              </button>
              <button
                type="button"
                onClick={() => setLang("ta")}
                aria-pressed={lang === "ta"}
                className={`px-2 py-0.5 text-[10px] font-semibold transition ${
                  lang === "ta" ? "bg-[#FBBF24] text-[#071930]" : "bg-transparent text-slate-200 hover:bg-slate-700"
                }`}
              >
                தமிழ்
              </button>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}

export function GovMasthead({ rightSlot }: { rightSlot?: React.ReactNode }) {
  return (
    <div className="bg-white border-b border-slate-300">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-3 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3.5">
          <GovEmblem className="w-14 h-14 shrink-0" />
          <div>
            <div className="text-xs font-semibold text-[#7F1D1D] tracking-wide">
              தமிழ்நாடு அரசு • GOVERNMENT OF TAMIL NADU (SYNTHETIC DEMO)
            </div>
            <div className="text-lg sm:text-xl font-bold text-[#003366] leading-tight">
              LoanTrack — Post-Disbursement Loan Utilisation Verification Portal
            </div>
            <div className="text-xs text-slate-600">
              கடன் பயன்பாடு சரிபார்ப்பு மற்றும் சான்று மேலாண்மை தளம்
            </div>
          </div>
        </div>
        {rightSlot ? (
          <div>{rightSlot}</div>
        ) : (
          <div className="hidden md:flex items-center gap-4 text-right text-xs text-slate-600">
            <div className="border-r border-slate-300 pr-4">
              <div className="font-semibold text-[#003366]">GIGW / Accessibility</div>
              <div>Human-Controlled Decisions</div>
            </div>
            <div>
              <div className="font-semibold text-[#138808]">Digital Public Infrastructure</div>
              <div>Evidence-Based Verification</div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export function GovNoticeStrip({ notice }: { notice?: string }) {
  return (
    <div className="bg-[#fffbeb] border-b border-amber-300">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-1.5 flex items-center gap-2.5 text-xs text-amber-950">
        <span className="px-2 py-0.5 bg-[#7F1D1D] text-white font-bold text-[10px] uppercase tracking-wider rounded-xs shrink-0">
          IMPORTANT NOTICE
        </span>
        <span className="font-medium">
          {notice ||
            "SYNTHETIC DEMO DATA — NOT REAL BENEFICIARY RECORDS. No government department endorsement or integration is implied."}
        </span>
      </div>
    </div>
  );
}

export function GovFooter() {
  return (
    <footer className="mt-auto bg-[#1a202c] text-slate-300 border-t-4 border-[#003366] text-xs">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 grid sm:grid-cols-3 gap-6 border-b border-slate-700">
        <div>
          <div className="font-bold text-white mb-1.5">LoanTrack — Tamil Nadu Portal</div>
          <p className="text-slate-400 leading-relaxed">
            Digitising post-disbursement verification for government-backed business loans.
            Beneficiaries upload bills online; officials review evidence centrally and escalate flagged cases for physical inspection.
          </p>
        </div>
        <div>
          <div className="font-bold text-white mb-1.5">Portal Governance</div>
          <ul className="space-y-1 text-slate-400">
            <li>• Final verification decisions remain with authorised human officials.</li>
            <li>• Automated ML extraction assists officer triage only.</li>
            <li>• Append-only human review &amp; audit trail enabled.</li>
          </ul>
        </div>
        <div>
          <div className="font-bold text-white mb-1.5">Environment &amp; Disclaimer</div>
          <p className="text-amber-300/90 leading-relaxed">
            Demo Environment — Fictional beneficiary &amp; invoice records only. Built for controlled evaluation and institutional pilot readiness.
          </p>
        </div>
      </div>
      <div className="bg-[#111827] py-2.5 text-center text-[11px] text-slate-400">
        © 2026 LoanTrack Verification Platform • தமிழ்நாடு கடன் பயன்பாடு சரிபார்ப்பு தளம் (Demo)
      </div>
    </footer>
  );
}
