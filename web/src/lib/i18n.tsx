"use client";

import React, { createContext, useContext, useEffect, useState } from "react";

export type Lang = "en" | "ta";

const DICTIONARY = {
  en: {
    govStrip: "Government of Tamil Nadu • Digital Loan-Utilisation Portal",
    skipToMain: "Skip to main content",
    humanControlled: "Human-Controlled Verification",
    navBeneficiary: "Beneficiary Portal",
    navDashboard: "Review Dashboard",
    navAnnotations: "Gold Annotation Queue",
    signOut: "Sign out",
    loginTitle: "Tamil Nadu Loan-Utilisation Tracking & Verification Platform",
    loginSubtitle:
      "Digitising post-disbursement verification for government-backed business loans. Beneficiaries submit bills and invoices online, while authorised officials review evidence in one centralised dashboard and escalate flagged cases for physical inspection.",
    signInHeading: "Authorised Portal Sign-In",
    signInSub: "Select a demo role or enter your departmental credentials.",
    signInBtn: "Sign in to Portal",
    signingIn: "Signing in...",
    benRef: "Beneficiary Reference",
    sanctionedAmt: "Sanctioned Amount",
    disbursedAmt: "Disbursed Amount",
    submittedEvidence: "Submitted Evidence",
    uploadHeading: "Upload Purchase Evidence",
    captureGuidance: "Document Capture Guidance",
    submitEvidence: "Submit Evidence",
    respondHeading: "Respond to Document Requests",
    submitResponse: "Submit Response",
    submittedHistoryHeading: "Submitted Purchase Evidence",
    colDocument: "Document",
    colVendor: "Vendor",
    colItems: "Items Extracted",
    colTotal: "Total",
    colStatus: "Status",
    officialTitle: "Official Verification Dashboard",
    officialConsole: "Centralised Evidence & Verification Console",
    loadDemo: "Load Fictional Demo (DEMO-BEN-001)",
    allQueueTab: "All Verification Cases",
    escalatedTab: "Physical Inspection Queue",
    queueHeading: "Assessment Review Queue",
    colAssessmentDoc: "Assessment / Doc",
    colBeneficiaryLoan: "Beneficiary / Loan",
    colVendorTotal: "Vendor & Total",
    colPriority: "Priority",
    colMachineStatus: "Machine Status",
    colHumanDecision: "Human Decision",
    colAction: "Action",
    reviewBtn: "Review",
    escalationBanner:
      "Escalated for Physical Field Inspection — Complete on-site verification checklist before recording final decision.",
    backToQueue: "Back to Queue",
    originalEvidence: "Original Submitted Evidence",
    extractedInvoice: "Extracted Invoice & Line Items",
    explainableSignals: "Explainable Review Signals",
    recordDecisionHeading: "Record Authorised Human Decision",
    recordDecisionBtn: "Record Decision",
    annotationsTitle: "Human Annotation & Gold Dataset Queue",
    annotationsSub:
      "Machine predictions are never automatically promoted to human-reviewed labels. Synthetic demo items remain strictly flagged.",
    exportCsv: "Export CSV",
    exportJson: "Export JSON",
    createAnnotationHeading: "Create / Override Purchase & Matching Annotation",
    saveAnnotationBtn: "Save Gold Annotation",
    annotationRecordsHeading: "Annotation Records",
  },
  ta: {
    govStrip: "தமிழ்நாடு அரசு • டிஜிட்டல் கடன் பயன்பாடு சரிபார்ப்பு தளம்",
    skipToMain: "முதன்மை உள்ளடக்கத்திற்குச் செல்லவும்",
    humanControlled: "மனித அதிகாரிகள் கட்டுப்பாட்டில் சரிபார்ப்பு",
    navBeneficiary: "பயனாளி தளம்",
    navDashboard: "அதிகாரி ஆய்வுப் பலகை",
    navAnnotations: "தரவு சரிபார்ப்பு வரிசை",
    signOut: "வெளியேறு",
    loginTitle: "தமிழ்நாடு கடன் பயன்பாடு கண்காணிப்பு மற்றும் சரிபார்ப்பு தளம்",
    loginSubtitle:
      "அரசு வழங்கிய தொழில் கடன்களுக்கான பில் மற்றும் ரசீது சரிபார்ப்பை டிஜிட்டல் மயமாக்கும் தளம். பயனாளிகள் ரசீதுகளை இணையத்தில் பதிவேற்றலாம்; அதிகாரிகள் மையப் பலகையில் ஆய்வு செய்து தேவைப்பட்டால் நேரடி கள ஆய்வுக்கு பரிந்துரைக்கலாம்.",
    signInHeading: "அங்கீகரிக்கப்பட்ட உள்நுழைவு",
    signInSub: "மாதிரிப் பாத்திரத்தைத் தேர்ந்தெடுக்கவும் அல்லது உள்நுழைவு விவரங்களை உள்ளிடவும்.",
    signInBtn: "தளத்தில் உள்நுழையவும்",
    signingIn: "உள்நுழைகிறது...",
    benRef: "பயனாளி குறிப்பு எண்",
    sanctionedAmt: "அனுமதிக்கப்பட்ட தொகை",
    disbursedAmt: "வழங்கப்பட்ட தொகை",
    submittedEvidence: "சமர்ப்பிக்கப்பட்ட சான்றுகள்",
    uploadHeading: "கொள்முதல் ரசீது பதிவேற்றம்",
    captureGuidance: "ஆவணப் புகைப்பட வழிகாட்டுதல்",
    submitEvidence: "சான்றைச் சமர்ப்பிக்கவும்",
    respondHeading: "ஆவணக் கோரிக்கைகளுக்கு பதிலளிக்கவும்",
    submitResponse: "பதிலைச் சமர்ப்பிக்கவும்",
    submittedHistoryHeading: "சமர்ப்பிக்கப்பட்ட கொள்முதல் சான்றுகள்",
    colDocument: "ஆவணம்",
    colVendor: "விற்பனையாளர்",
    colItems: "பிரித்தெடுத்த பொருட்கள்",
    colTotal: "மொத்தத் தொகை",
    colStatus: "நிலை",
    officialTitle: "அதிகாரி சரிபார்ப்புப் பலகை",
    officialConsole: "மைய சான்று மற்றும் சரிபார்ப்புப் பணியகம்",
    loadDemo: "மாதிரி தரவை ஏற்றவும் (DEMO-BEN-001)",
    allQueueTab: "அனைத்து சரிபார்ப்பு வழக்குகள்",
    escalatedTab: "நேரடி கள ஆய்வு வரிசை",
    queueHeading: "மதிப்பீட்டு ஆய்வு வரிசை",
    colAssessmentDoc: "மதிப்பீடு / ஆவணம்",
    colBeneficiaryLoan: "பயனாளி / கடன்",
    colVendorTotal: "விற்பனையாளர் & தொகை",
    colPriority: "முன்னுரிமை",
    colMachineStatus: "இயந்திர நிலை",
    colHumanDecision: "அதிகாரி முடிவு",
    colAction: "செயல்",
    reviewBtn: "ஆய்வு செய்க",
    escalationBanner:
      "நேரடி கள ஆய்வுக்கு பரிந்துரைக்கப்பட்டது — இறுதி முடிவைப் பதிவு செய்வதற்கு முன் களச் சரிபார்ப்புப் பட்டியலை முடிக்கவும்.",
    backToQueue: "வரிசைக்குத் திரும்பு",
    originalEvidence: "சமர்ப்பிக்கப்பட்ட அசல் சான்று",
    extractedInvoice: "பிரித்தெடுக்கப்பட்ட ரசீது மற்றும் பொருட்கள்",
    explainableSignals: "விளக்கக்கூடிய ஆய்வு சிக்னல்கள்",
    recordDecisionHeading: "அங்கீகரிக்கப்பட்ட அதிகாரி முடிவைப் பதிவு செய்க",
    recordDecisionBtn: "முடிவைப் பதிவு செய்க",
    annotationsTitle: "மனித குறிப்பு & தங்கத் தரவு வரிசை",
    annotationsSub:
      "இயந்திர கணிப்புகள் தானாகவே மனித-மதிப்பாய்வு லேபிள்களாக மாற்றப்படாது. மாதிரி தரவுகள் தனித்தனியாகக் குறிக்கப்படும்.",
    exportCsv: "CSV ஏற்றுமதி",
    exportJson: "JSON ஏற்றுமதி",
    createAnnotationHeading: "கொள்முதல் & பொருத்தக் குறிப்பை உருவாக்கு / திருத்து",
    saveAnnotationBtn: "குறிப்பைச் சேமிக்கவும்",
    annotationRecordsHeading: "குறிப்புப் பதிவுகள்",
  },
} as const;

export type TranslationKey = keyof typeof DICTIONARY.en;

interface LanguageContextValue {
  lang: Lang;
  setLang: (l: Lang) => void;
  t: (key: TranslationKey) => string;
}

const LanguageContext = createContext<LanguageContextValue>({
  lang: "en",
  setLang: () => {},
  t: (key) => DICTIONARY.en[key],
});

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>("en");

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem("loantrack_lang");
      if (saved === "ta" || saved === "en") {
        setLangState(saved);
      }
    } catch {
      // Ignore storage errors in restricted environments
    }
  }, []);

  function setLang(next: Lang) {
    setLangState(next);
    try {
      window.localStorage.setItem("loantrack_lang", next);
    } catch {
      // Ignore storage errors
    }
  }

  function t(key: TranslationKey): string {
    return DICTIONARY[lang][key] || DICTIONARY.en[key];
  }

  return (
    <LanguageContext.Provider value={{ lang, setLang, t }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  return useContext(LanguageContext);
}
