"use client";

import React, { useEffect, useState } from "react";
import { useLanguage } from "@/lib/i18n";

/**
 * Portal logo image supplied by the project owner.
 */
export function PortalMark({ className = "w-14 h-14" }: { className?: string }) {
  return (
    <img
      src="/loantrack-logo.jpg"
      alt="LoanTrack Portal Seal"
      className={`${className} object-contain shrink-0`}
    />
  );
}

export function GovUtilityStrip() {
  const { lang, setLang, t } = useLanguage();
  const [fontScale, setFontScale] = useState<"sm" | "md" | "lg">("md");
  const [highContrast, setHighContrast] = useState(false);

  useEffect(() => {
    const root = document.documentElement;
    if (fontScale === "sm") root.style.fontSize = "15px";
    else if (fontScale === "lg") root.style.fontSize = "18px";
    else root.style.fontSize = "16px";
  }, [fontScale]);

  useEffect(() => {
    const root = document.documentElement;
    if (highContrast) root.classList.add("high-contrast");
    else root.classList.remove("high-contrast");
  }, [highContrast]);

  return (
    <div className="bg-[#1b2a4a] text-slate-100 text-xs border-b border-slate-700">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-1.5 flex flex-wrap items-center justify-between gap-2">
        <div className="font-medium text-slate-100">{t("prototypeTopTag")}</div>
        <div className="flex flex-wrap items-center gap-3 text-slate-100">
          <a
            href="#main-content"
            className="hover:underline focus-visible:outline-2 focus-visible:outline-amber-300 px-1"
          >
            {t("skipToMain")}
          </a>
          <span className="text-slate-400 hidden sm:inline">|</span>
          <div className="hidden sm:inline-flex items-center gap-1" aria-label="Text size controls">
            <button
              type="button"
              onClick={() => setFontScale("sm")}
              className={`px-2 py-0.5 border border-slate-400 text-xs focus-visible:outline-2 focus-visible:outline-amber-300 ${
                fontScale === "sm" ? "bg-white text-[#003366] font-bold" : "hover:bg-slate-700"
              }`}
              title="Decrease text size"
            >
              A-
            </button>
            <button
              type="button"
              onClick={() => setFontScale("md")}
              className={`px-2 py-0.5 border border-slate-400 text-xs focus-visible:outline-2 focus-visible:outline-amber-300 ${
                fontScale === "md" ? "bg-white text-[#003366] font-bold" : "hover:bg-slate-700"
              }`}
              title="Normal text size"
            >
              A
            </button>
            <button
              type="button"
              onClick={() => setFontScale("lg")}
              className={`px-2 py-0.5 border border-slate-400 text-xs focus-visible:outline-2 focus-visible:outline-amber-300 ${
                fontScale === "lg" ? "bg-white text-[#003366] font-bold" : "hover:bg-slate-700"
              }`}
              title="Increase text size"
            >
              A+
            </button>
          </div>
          <span className="text-slate-400 hidden sm:inline">|</span>
          <button
            type="button"
            onClick={() => setHighContrast((v) => !v)}
            aria-pressed={highContrast}
            className={`px-2.5 py-0.5 border text-xs font-medium transition focus-visible:outline-2 focus-visible:outline-amber-300 ${
              highContrast
                ? "bg-yellow-300 text-black border-yellow-400 font-bold"
                : "border-slate-400 text-slate-100 hover:bg-slate-700"
            }`}
          >
            {highContrast ? t("normalContrast") : t("highContrast")}
          </button>
          <span className="text-slate-400">|</span>
          <div className="inline-flex items-center border border-slate-400 overflow-hidden" role="group" aria-label="Language toggle">
            <button
              type="button"
              onClick={() => setLang("en")}
              aria-pressed={lang === "en"}
              className={`px-2.5 py-0.5 text-xs font-semibold transition focus-visible:outline-2 focus-visible:outline-amber-300 ${
                lang === "en" ? "bg-amber-300 text-[#002244]" : "bg-transparent text-slate-100 hover:bg-slate-700"
              }`}
            >
              English
            </button>
            <button
              type="button"
              onClick={() => setLang("ta")}
              aria-pressed={lang === "ta"}
              className={`px-2.5 py-0.5 text-xs font-semibold transition focus-visible:outline-2 focus-visible:outline-amber-300 ${
                lang === "ta" ? "bg-amber-300 text-[#002244]" : "bg-transparent text-slate-100 hover:bg-slate-700"
              }`}
            >
              தமிழ்
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export function GovMasthead({ rightSlot }: { rightSlot?: React.ReactNode }) {
  const { t } = useLanguage();

  return (
    <div className="bg-white border-b border-slate-300">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-3.5 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <PortalMark className="w-14 h-14 shrink-0" />
          <div>
            <div className="text-xs font-bold text-[#7F1D1D] tracking-wide">
              {t("mastheadBadge")}
            </div>
            <div className="text-lg sm:text-xl font-bold text-[#003366] leading-snug">
              {t("mastheadTitle")}
            </div>
            <div className="text-xs sm:text-sm text-slate-600">{t("mastheadSub")}</div>
          </div>
        </div>
        {rightSlot ? (
          <div>{rightSlot}</div>
        ) : (
          <div className="hidden md:flex items-center gap-5 text-right text-xs text-slate-700">
            <div className="border-r border-slate-300 pr-5">
              <div className="font-bold text-[#003366]">{t("gigwLabel")}</div>
              <div>{t("humanControlled")}</div>
            </div>
            <div>
              <div className="font-bold text-[#138808]">{t("dpiLabel")}</div>
              <div>{t("evidenceBased")}</div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export function GovNoticeStrip({ notice }: { notice?: string }) {
  const { t } = useLanguage();

  return (
    <div className="bg-[#fffbeb] border-b border-amber-300">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-2 flex items-center gap-3 text-xs sm:text-sm text-amber-950">
        <span className="px-2.5 py-0.5 bg-[#7F1D1D] text-white font-bold text-xs uppercase tracking-wider shrink-0">
          {t("importantNoticeTag")}
        </span>
        <span className="font-medium">{notice || t("demoBannerFull")}</span>
      </div>
    </div>
  );
}

export function GovFooter() {
  const { t } = useLanguage();

  return (
    <footer className="mt-auto bg-[#1a202c] text-slate-200 border-t-4 border-[#003366] text-xs sm:text-sm">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 grid sm:grid-cols-3 gap-6 border-b border-slate-700">
        <div>
          <div className="font-bold text-white mb-1.5">{t("footerCol1Title")}</div>
          <p className="text-slate-300 text-xs leading-relaxed">{t("footerCol1Desc")}</p>
        </div>
        <div>
          <div className="font-bold text-white mb-1.5">{t("footerCol2Title")}</div>
          <ul className="space-y-1 text-slate-300 text-xs">
            <li>• {t("footerCol2Item1")}</li>
            <li>• {t("footerCol2Item2")}</li>
            <li>• {t("footerCol2Item3")}</li>
          </ul>
        </div>
        <div>
          <div className="font-bold text-white mb-1.5">{t("footerCol3Title")}</div>
          <p className="text-amber-300 text-xs leading-relaxed">{t("footerCol3Desc")}</p>
        </div>
      </div>
      <div className="bg-[#111827] py-2.5 text-center text-xs text-slate-300">
        © 2026 {t("footerCopyright")}
      </div>
    </footer>
  );
}
