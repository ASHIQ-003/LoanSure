"use client";

import React, { createContext, useContext, useEffect, useState } from "react";

export type Lang = "en" | "ta";

const DICTIONARY = {
  en: {
    // Utility & Masthead
    prototypeTopTag: "LoanTrack Prototype • Digital Loan-Utilisation Verification Service (Synthetic Demo)",
    skipToMain: "Skip to main content",
    highContrast: "High Contrast",
    normalContrast: "Standard",
    mastheadBadge: "PROTOTYPE PLATFORM • SYNTHETIC DEMO DATA • NO GOVERNMENT AFFILIATION IMPLIED",
    mastheadTitle: "LoanTrack — Loan-Utilisation Verification Portal",
    mastheadSub: "Post-Disbursement Evidence Submission, Automated Triage & Human Official Review",
    gigwLabel: "Accessibility Features",
    humanControlled: "Human-Controlled Decisions",
    dpiLabel: "Prototype Architecture",
    evidenceBased: "Evidence-Based Review",
    importantNoticeTag: "IMPORTANT NOTICE",
    demoBannerFull:
      "SYNTHETIC DEMO DATA — NOT REAL BENEFICIARY RECORDS. No government department endorsement or integration is implied. Final verification decisions always remain with authorised human officials.",

    // Nav & Auth
    navHome: "Portal Home",
    navProcess: "Verification Process",
    navLogin: "Sign In",
    navDemo: "Hackathon Demo Access",
    navBeneficiary: "Beneficiary Portal",
    navDashboard: "Review Dashboard",
    navAnnotations: "Gold Annotation Queue",
    signOut: "Sign out",
    roleLabel: "Role",

    // Login Page
    loginTitle: "Digital Loan-Utilisation Tracking & Verification",
    loginSubtitle:
      "A structured verification portal for post-disbursement business loan monitoring. Beneficiaries submit purchase bills and invoices online, automated analysis extracts items and compares them with the sanctioned plan, and authorised officials review all evidence centrally with physical inspection escalation.",
    workflowHeading: "End-to-End Verification Workflow",
    step1Title: "1. Online Bill & Invoice Submission (Beneficiary)",
    step1Desc:
      "Beneficiaries upload purchase bills (JPG, PNG, PDF). Extraction captures supplier details, GSTIN, totals, and line items.",
    step2Title: "2. Sanctioned Plan Comparison & Anomaly Triage",
    step2Desc:
      "Items are classified against the approved business plan and flagged for potential duplicate bills or purpose mismatches.",
    step3Title: "3. Centralised Official Review & Physical Inspection Escalation",
    step3Desc:
      "Officials inspect evidence side-by-side, request clarifications, or escalate flagged cases for physical field verification.",
    transparencyNoticeTitle: "Transparency & Human Control:",
    transparencyNoticeBody:
      "Automated extraction and priority flags assist officer triage only. Final verification decisions always remain with authorised human officials.",
    signInHeading: "Portal Sign-In",
    signInSub: "Select your access category and enter your credentials.",
    tabBeneficiary: "Beneficiary Access",
    tabDepartmental: "Departmental Officer",
    beneficiaryLoginHint: "For loan beneficiaries uploading bills, tracking status, or responding to document requests.",
    departmentalLoginHint:
      "For Verification Officials (OFF-101) and Senior Adjudicators (ADJ-201) reviewing evidence, escalation queues, and gold annotations.",
    userIdLabel: "User Reference ID",
    passwordLabel: "Password",
    signInBtn: "Sign in to Portal",
    signingIn: "Signing in...",
    demoSectionHeading: "Hackathon / Evaluator Demo Access (Synthetic Data)",
    demoSectionSub:
      "One-click sign-in for demonstration and evaluation. All accounts below use fictional records only.",
    demoBenTitle: "Beneficiary Portal (DEMO-BEN-001)",
    demoBenDesc: "Upload invoices & respond to document requests",
    demoOffTitle: "Verification Official (OFF-101)",
    demoOffDesc: "Review queue, side-by-side verification & escalation",
    demoAdjTitle: "Senior Adjudicator (ADJ-201)",
    demoAdjDesc: "Gold annotation queue, disagreement resolution & export",

    // Beneficiary Page
    benRef: "Beneficiary Reference",
    approvedActivityLabel: "Approved Activity",
    noProjectLoaded: "No registered loan project loaded yet.",
    sanctionedAmt: "Sanctioned Amount",
    disbursedAmt: "Disbursed Amount",
    notRecorded: "Not recorded",
    submittedEvidence: "Submitted Evidence",
    documentUnit: "document(s)",
    uploadHeading: "Upload Purchase Evidence",
    captureGuidance: "Document Capture Guidance",
    guide1: "Ensure the entire receipt and all four corners are visible.",
    guide2: "Avoid flash glare and hold the camera steady.",
    guide3: "Improve lighting and retake unclear photographs.",
    guide4: "Supported formats: JPG, JPEG, PNG, PDF.",
    selectInvoiceLabel: "Select Invoice or Receipt File",
    selectedLabel: "Selected",
    processingEvidence: "Processing evidence",
    uploadingExtracting: "Uploading & Extracting...",
    submitEvidence: "Submit Evidence",
    submissionRecorded: "Submission Recorded",
    vendorLabel: "Vendor",
    notDetected: "Not detected",
    grandTotalLabel: "Grand Total",
    qualityNotesLabel: "Quality / Document Notes",
    respondHeading: "Respond to Document Requests",
    statusInfoRequested: "Status: Additional documentation or clearer image requested",
    selectBtn: "Select",
    noOutstandingRequests:
      "No outstanding official requests. You may still submit supporting explanations below.",
    responseTypeLabel: "Response Type",
    respResubmission: "Corrected Photograph / Resubmission",
    respAdditional: "Additional Invoice / Supporting Document",
    respExplanation: "Supporting Explanation",
    refDocIdLabel: "Reference Document ID (optional)",
    explanationLabel: "Explanation / Details",
    attachFileLabel: "Attach File (optional)",
    submitResponse: "Submit Response",
    submittedHistoryHeading: "Submitted Purchase Evidence",
    noSubmissionsYet: "No submissions recorded yet.",
    colDocument: "Document",
    colVendor: "Vendor",
    colItems: "Items Extracted",
    colTotal: "Total",
    colStatus: "Status",
    underOfficialReview: "Under Official Review",

    // Official Dashboard
    officialConsole: "Centralised Evidence & Verification Console",
    officialTitle: "Official Verification Dashboard",
    officialSubtitle:
      "Review priorities assist officer triage only and are never automated findings of fraud. Escalate cases requiring field verification for physical inspection.",
    loadDemo: "Load Fictional Demo (DEMO-BEN-001)",
    seedingDemo: "Seeding Demo...",
    kpiRegistered: "Registered Cases",
    kpiAwaiting: "Awaiting Review",
    kpiInfoReq: "Info Requested",
    kpiDuplicate: "Duplicate Reviews",
    kpiMismatch: "Purpose Mismatch",
    kpiCompleted: "Completed Reviews",
    allQueueTab: "All Verification Cases",
    escalatedTab: "Physical Inspection Queue",
    queueHeading: "Assessment Review Queue",
    allPriorities: "All Priorities",
    allReviewStatuses: "All Review Statuses",
    allDecisions: "All Decisions",
    searchPlaceholder: "Search vendor / doc...",
    goBtn: "Go",
    emptyQueueMsg:
      'No assessments match the current filter. Click "Load Fictional Demo (DEMO-BEN-001)" above to populate sample cases.',
    colAssessmentDoc: "Assessment / Doc",
    colBeneficiaryLoan: "Beneficiary / Loan",
    colVendorTotal: "Vendor & Total",
    colPriority: "Priority",
    colMachineStatus: "Machine Status",
    colHumanDecision: "Human Decision",
    colAction: "Action",
    reviewBtn: "Review",
    showingLabel: "Showing",
    ofLabel: "of",
    prevBtn: "Prev",
    nextBtn: "Next",

    // Assessment Detail
    backToQueue: "Back to Queue",
    assessmentLabel: "Assessment",
    decisionLabel: "Decision",
    originalEvidence: "Original Submitted Evidence",
    previewUnavailable: "Preview unavailable for document",
    loanIdLabel: "Loan ID",
    beneficiaryRefLabel: "Beneficiary Ref",
    duplicateSignalLabel: "Duplicate Signal",
    budgetStatusLabel: "Budget Status",
    supplierGstinLabel: "Supplier GSTIN",
    extractedInvoice: "Extracted Invoice & Line Items",
    supplierLabel: "Supplier",
    invoiceNumLabel: "Invoice #",
    dateLabel: "Date",
    queueGoldBtn: "Queue for Gold Annotation",
    explainableSignals: "Explainable Review Signals",
    recordDecisionHeading: "Record Authorised Human Decision",
    escalationBanner:
      "Escalated for Physical Field Inspection — Complete on-site verification checklist before recording final decision.",
    districtPlaceholder: "District / Taluk / Block (e.g., Madurai North)",
    gpsPlaceholder: "GPS / Site Ref (e.g., 9.9252° N, 78.1198° E)",
    checkAssetPresent: "Asset physically present",
    checkSerialMatches: "Serial / model matches bill",
    checkPremisesActive: "Business active at site",
    sitePhotoLabel: "Geo-Tagged Site Visit Photo (optional, JPG/PNG/PDF)",
    officialDecisionLabel: "Official Decision",
    decisionReasonLabel: "Decision Reason (Required)",
    decisionReasonPlaceholder: "Cite supporting evidence or discrepancy...",
    recordDecisionBtn: "Record Decision",
    confirmBtn: "Confirm",
    cancelBtn: "Cancel",
    auditHistoryHeading: "Append-Only Human Audit History",

    // Annotations Page
    qaBadge: "Quality Assurance & Adjudication",
    annotationsTitle: "Human Annotation & Gold Dataset Queue",
    annotationsSub:
      "Machine predictions are never automatically promoted to human-reviewed labels. Synthetic demo items remain strictly flagged.",
    exportCsv: "Export CSV",
    exportJson: "Export JSON",
    createAnnotationHeading: "Create / Override Purchase & Matching Annotation",
    purchaseDescLabel: "Purchase Description",
    humanCategoryLabel: "Human Category",
    categoryReviewActionLabel: "Category Review Action",
    humanMatchingDecisionLabel: "Human Matching Decision",
    overrideReasonLabel: "Override Reason (required if overriding model)",
    reviewerCommentsLabel: "Reviewer Comments",
    saveAnnotationBtn: "Save Gold Annotation",
    annotationRecordsHeading: "Annotation Records",
    noAnnotationsYet: "No annotations yet. Queue items from an assessment detail view or create one above.",
    confirm2ndReviewBtn: "Confirm 2nd Review",
    adjudicateBtn: "Adjudicate Final Gold Label",

    // Footer
    footerCol1Title: "LoanTrack — Prototype Verification Portal",
    footerCol1Desc:
      "Digitising post-disbursement business loan verification. Beneficiaries upload bills online; officials review evidence centrally and escalate flagged cases for physical inspection.",
    footerCol2Title: "Governance & Safeguards",
    footerCol2Item1: "Final verification decisions remain with authorised human officials.",
    footerCol2Item2: "Automated ML extraction assists officer triage only.",
    footerCol2Item3: "Append-only human review & audit trail enabled.",
    footerCol3Title: "Prototype Disclaimer",
    footerCol3Desc:
      "This is a prototype platform using synthetic demo data. No official government department affiliation or endorsement is implied.",
    footerCopyright: "LoanTrack Prototype • Digital Loan-Utilisation Verification Portal (Synthetic Demo)",
  },
  ta: {
    // Utility & Masthead
    prototypeTopTag: "LoanTrack முன்மாதிரி • டிஜிட்டல் கடன் பயன்பாடு சரிபார்ப்புச் சேவை (மாதிரித் தரவு)",
    skipToMain: "முதன்மை உள்ளடக்கத்திற்குச் செல்லவும்",
    highContrast: "உயர் மாறுபாடு",
    normalContrast: "சாதாரண நிலை",
    mastheadBadge: "முன்மாதிரி தளம் • செயற்கை மாதிரித் தரவு • அரசு இணைப்பு அல்ல",
    mastheadTitle: "LoanTrack — கடன் பயன்பாடு சரிபார்ப்பு தளம்",
    mastheadSub: "கடன் பட்டுவாடாவுக்குப் பின் சான்று சமர்ப்பிப்பு, தானியங்கி ஆய்வு மற்றும் அதிகாரி சரிபார்ப்பு",
    gigwLabel: "அணுகல்தன்மை வசதிகள்",
    humanControlled: "மனித அதிகாரிகள் முடிவு",
    dpiLabel: "முன்மாதிரி கட்டமைப்பு",
    evidenceBased: "சான்று அடிப்படையிலான ஆய்வு",
    importantNoticeTag: "முக்கிய அறிவிப்பு",
    demoBannerFull:
      "மாதிரித் தரவு — உண்மையான பயனாளி பதிவுகள் அல்ல. எந்த அரசுத் துறையின் அங்கீகாரமும் இணைப்பும் குறிக்கப்படவில்லை. இறுதி சரிபார்ப்பு முடிவுகள் எப்போதும் அங்கீகரிக்கப்பட்ட மனித அதிகாரிகளிடமே இருக்கும்.",

    // Nav & Auth
    navHome: "முகப்பு",
    navProcess: "சரிபார்ப்பு முறை",
    navLogin: "உள்நுழைவு",
    navDemo: "மாதிரி உள்நுழைவு",
    navBeneficiary: "பயனாளி தளம்",
    navDashboard: "அதிகாரி ஆய்வுப் பலகை",
    navAnnotations: "தரவு சரிபார்ப்பு வரிசை",
    signOut: "வெளியேறு",
    roleLabel: "பங்கு",

    // Login Page
    loginTitle: "டிஜிட்டல் கடன் பயன்பாடு கண்காணிப்பு மற்றும் சரிபார்ப்பு",
    loginSubtitle:
      "தொழில் கடன்களுக்கான பட்டுவாடா-பின் சரிபார்ப்புத் தளம். பயனாளிகள் கொள்முதல் ரசீதுகளை இணையத்தில் பதிவேற்றலாம்; தானியங்கி பகுப்பாய்வு பொருட்களைப் பிரித்தெடுத்து அனுமதிக்கப்பட்ட திட்டத்துடன் ஒப்பிடும்; அதிகாரிகள் மையப் பலகையில் ஆய்வு செய்து தேவைப்பட்டால் கள ஆய்வுக்குப் பரிந்துரைப்பார்கள்.",
    workflowHeading: "முழுமையான சரிபார்ப்புச் செயல்முறை",
    step1Title: "1. இணைய வழி பில் & ரசீது சமர்ப்பிப்பு (பயனாளி)",
    step1Desc:
      "பயனாளிகள் கொள்முதல் ரசீதுகளை (JPG, PNG, PDF) பதிவேற்றுகிறார்கள். விற்பனையாளர், GSTIN, மொத்தத் தொகை மற்றும் பொருட்கள் பிரித்தெடுக்கப்படும்.",
    step2Title: "2. அனுமதிக்கப்பட்ட திட்ட ஒப்பீடு & முரண்பாடு ஆய்வு",
    step2Desc:
      "அனுமதிக்கப்பட்ட தொழில் திட்டத்துடன் பொருட்கள் ஒப்பிடப்பட்டு, இரட்டை பில்கள் அல்லது பொருந்தாத செலவுகள் குறிக்கப்படும்.",
    step3Title: "3. மைய அதிகாரி ஆய்வு & நேரடி கள ஆய்வுப் பரிந்துரை",
    step3Desc:
      "அதிகாரிகள் சான்றுகளை நேரில் ஒப்பிட்டு இறுதி முடிவைப் பதிவு செய்வர் அல்லது கள ஆய்வுக்குப் பரிந்துரைப்பர்.",
    transparencyNoticeTitle: "வெளிப்படைத்தன்மை மற்றும் மனிதக் கட்டுப்பாடு:",
    transparencyNoticeBody:
      "தானியங்கி பகுப்பாய்வு மற்றும் முன்னுரிமைக் குறியீடுகள் அதிகாரி ஆய்வுக்கு மட்டுமே உதவும். இறுதி முடிவுகள் எப்போதும் மனித அதிகாரிகளிடமே இருக்கும்.",
    signInHeading: "தள உள்நுழைவு",
    signInSub: "உங்கள் அணுகல் வகையைத் தேர்ந்தெடுத்து உள்நுழைவு விவரங்களை உள்ளிடவும்.",
    tabBeneficiary: "பயனாளி அணுகல்",
    tabDepartmental: "துறை அதிகாரி",
    beneficiaryLoginHint: "பில்களைப் பதிவேற்ற, நிலையைப் பார்க்க அல்லது விளக்கமளிக்க பயனாளிகளுக்கான உள்நுழைவு.",
    departmentalLoginHint:
      "சான்றுகள், கள ஆய்வு வரிசைகள் மற்றும் தரவுத் தணிக்கைகளை ஆய்வு செய்யும் சரிபார்ப்பு அதிகாரிகள் (OFF-101) மற்றும் மூத்த நடுவர்களுக்கான (ADJ-201) உள்நுழைவு.",
    userIdLabel: "பயனர் குறிப்பு எண் (ID)",
    passwordLabel: "கடவுச்சொல்",
    signInBtn: "தளத்தில் உள்நுழையவும்",
    signingIn: "உள்நுழைகிறது...",
    demoSectionHeading: "ஹேக்கத்தான் / மதிப்பீட்டாளர் மாதிரி அணுகல் (மாதிரித் தரவு)",
    demoSectionSub:
      "சோதனை மற்றும் மதிப்பீட்டிற்கான ஒரு-கிளிக் உள்நுழைவு. கீழே உள்ள அனைத்தும் கற்பனை மாதிரிக் கணக்குகள் மட்டுமே.",
    demoBenTitle: "பயனாளி தளம் (DEMO-BEN-001)",
    demoBenDesc: "ரசீதுகளைப் பதிவேற்றவும் & கோரிக்கைகளுக்கு பதிலளிக்கவும்",
    demoOffTitle: "சரிபார்ப்பு அதிகாரி (OFF-101)",
    demoOffDesc: "ஆய்வு வரிசை, சான்று சரிபார்ப்பு & கள ஆய்வுப் பரிந்துரை",
    demoAdjTitle: "மூத்த நடுவர் (ADJ-201)",
    demoAdjDesc: "தரவு சரிபார்ப்பு வரிசை, முரண்பாடு தீர்வு & ஏற்றுமதி",

    // Beneficiary Page
    benRef: "பயனாளி குறிப்பு எண்",
    approvedActivityLabel: "அனுமதிக்கப்பட்ட தொழில்",
    noProjectLoaded: "பதிவு செய்யப்பட்ட கடன் திட்டம் இன்னும் ஏற்றப்படவில்லை.",
    sanctionedAmt: "அனுமதிக்கப்பட்ட தொகை",
    disbursedAmt: "வழங்கப்பட்ட தொகை",
    notRecorded: "பதிவு செய்யப்படவில்லை",
    submittedEvidence: "சமர்ப்பிக்கப்பட்ட சான்றுகள்",
    documentUnit: "ஆவணம்(கள்)",
    uploadHeading: "கொள்முதல் ரசீது பதிவேற்றம்",
    captureGuidance: "ஆவணப் புகைப்பட வழிகாட்டுதல்",
    guide1: "ரசீதின் முழுப் பகுதியும் நான்கு மூலைகளும் தெளிவாகத் தெரிவதை உறுதிசெய்க.",
    guide2: "பிளாஷ் ஒளிப் பிரதிபலிப்பைத் தவிர்த்து கேமராவை அசையாமல் பிடிக்கவும்.",
    guide3: "நல்ல வெளிச்சத்தில் தெளிவற்ற புகைப்படங்களை மீண்டும் எடுக்கவும்.",
    guide4: "ஆதரிக்கப்படும் வடிவங்கள்: JPG, JPEG, PNG, PDF.",
    selectInvoiceLabel: "பில் அல்லது ரசீது கோப்பைத் தேர்ந்தெடுக்கவும்",
    selectedLabel: "தேர்ந்தெடுக்கப்பட்டது",
    processingEvidence: "சான்று செயலாக்கப்படுகிறது",
    uploadingExtracting: "பதிவேற்றிப் பிரித்தெடுக்கிறது...",
    submitEvidence: "சான்றைச் சமர்ப்பிக்கவும்",
    submissionRecorded: "சமர்ப்பிப்பு பதிவு செய்யப்பட்டது",
    vendorLabel: "விற்பனையாளர்",
    notDetected: "கண்டறியப்படவில்லை",
    grandTotalLabel: "மொத்தத் தொகை",
    qualityNotesLabel: "தரம் / ஆவணக் குறிப்புகள்",
    respondHeading: "ஆவணக் கோரிக்கைகளுக்கு பதிலளிக்கவும்",
    statusInfoRequested: "நிலை: கூடுதல் ஆவணம் அல்லது தெளிவான புகைப்படம் கோரப்பட்டுள்ளது",
    selectBtn: "தேர்வு செய்க",
    noOutstandingRequests:
      "நிலுவையில் உள்ள அதிகாரி கோரிக்கைகள் இல்லை. இருப்பினும் கீழே விளக்கங்களைச் சமர்ப்பிக்கலாம்.",
    responseTypeLabel: "பதில் வகை",
    respResubmission: "திருத்தப்பட்ட புகைப்படம் / மறுசமர்ப்பிப்பு",
    respAdditional: "கூடுதல் ரசீது / துணை ஆவணம்",
    respExplanation: "துணை விளக்கம்",
    refDocIdLabel: "குறிப்பு ஆவண எண் (விருப்பத்திற்குரியது)",
    explanationLabel: "விளக்கம் / விவரங்கள்",
    attachFileLabel: "கோப்பை இணைக்கவும் (விருப்பத்திற்குரியது)",
    submitResponse: "பதிலைச் சமர்ப்பிக்கவும்",
    submittedHistoryHeading: "சமர்ப்பிக்கப்பட்ட கொள்முதல் சான்றுகள்",
    noSubmissionsYet: "இன்னும் எந்தச் சமர்ப்பிப்பும் பதிவு செய்யப்படவில்லை.",
    colDocument: "ஆவணம்",
    colVendor: "விற்பனையாளர்",
    colItems: "பிரித்தெடுத்த பொருட்கள்",
    colTotal: "மொத்தத் தொகை",
    colStatus: "நிலை",
    underOfficialReview: "அதிகாரி ஆய்வில் உள்ளது",

    // Official Dashboard
    officialConsole: "மைய சான்று மற்றும் சரிபார்ப்புப் பணியகம்",
    officialTitle: "அதிகாரி சரிபார்ப்புப் பலகை",
    officialSubtitle:
      "முன்னுரிமை நிலைகள் அதிகாரி ஆய்வுக்கு மட்டுமே உதவும்; அவை தானியங்கி மோசடித் தீர்ப்புகள் அல்ல. கள ஆய்வு தேவைப்படும் வழக்குகளைப் பரிந்துரைக்கவும்.",
    loadDemo: "மாதிரித் தரவை ஏற்றவும் (DEMO-BEN-001)",
    seedingDemo: "மாதிரித் தரவு ஏற்றப்படுகிறது...",
    kpiRegistered: "பதிவு செய்த வழக்குகள்",
    kpiAwaiting: "ஆய்வுக்குக் காத்திருப்பவை",
    kpiInfoReq: "தகவல் கோரப்பட்டவை",
    kpiDuplicate: "இரட்டைப் பில் ஆய்வுகள்",
    kpiMismatch: "நோக்கம் பொருந்தாதவை",
    kpiCompleted: "முடிந்த மனித ஆய்வுகள்",
    allQueueTab: "அனைத்து சரிபார்ப்பு வழக்குகள்",
    escalatedTab: "நேரடி கள ஆய்வு வரிசை",
    queueHeading: "மதிப்பீட்டு ஆய்வு வரிசை",
    allPriorities: "அனைத்து முன்னுரிமைகள்",
    allReviewStatuses: "அனைத்து ஆய்வு நிலைகள்",
    allDecisions: "அனைத்து முடிவுகள்",
    searchPlaceholder: "விற்பனையாளர் / ஆவணம் தேடுக...",
    goBtn: "தேடு",
    emptyQueueMsg:
      'தற்போதைய வடிகட்டிக்குப் பொருந்தும் மதிப்பீடுகள் இல்லை. மாதிரி வழக்குகளை நிரப்ப மேலே உள்ள "மாதிரித் தரவை ஏற்றவும்" பொத்தானை அழுத்தவும்.',
    colAssessmentDoc: "மதிப்பீடு / ஆவணம்",
    colBeneficiaryLoan: "பயனாளி / கடன்",
    colVendorTotal: "விற்பனையாளர் & தொகை",
    colPriority: "முன்னுரிமை",
    colMachineStatus: "இயந்திர நிலை",
    colHumanDecision: "அதிகாரி முடிவு",
    colAction: "செயல்",
    reviewBtn: "ஆய்வு செய்க",
    showingLabel: "காட்டுவது",
    ofLabel: "/",
    prevBtn: "முந்தைய",
    nextBtn: "அடுத்த",

    // Assessment Detail
    backToQueue: "வரிசைக்குத் திரும்பு",
    assessmentLabel: "மதிப்பீடு",
    decisionLabel: "முடிவு",
    originalEvidence: "சமர்ப்பிக்கப்பட்ட அசல் சான்று",
    previewUnavailable: "ஆவண முன்னோட்டம் கிடைக்கவில்லை",
    loanIdLabel: "கடன் எண்",
    beneficiaryRefLabel: "பயனாளி குறிப்பு",
    duplicateSignalLabel: "இரட்டைப் பில் சிக்னல்",
    budgetStatusLabel: "பட்ஜெட் நிலை",
    supplierGstinLabel: "விற்பனையாளர் GSTIN",
    extractedInvoice: "பிரித்தெடுக்கப்பட்ட ரசீது மற்றும் பொருட்கள்",
    supplierLabel: "விற்பனையாளர்",
    invoiceNumLabel: "ரசீது எண்",
    dateLabel: "தேதி",
    queueGoldBtn: "தங்கத் தரவு வரிசையில் சேர்",
    explainableSignals: "விளக்கக்கூடிய ஆய்வு சிக்னல்கள்",
    recordDecisionHeading: "அங்கீகரிக்கப்பட்ட அதிகாரி முடிவைப் பதிவு செய்க",
    escalationBanner:
      "நேரடி கள ஆய்வுக்குப் பரிந்துரைக்கப்பட்டது — இறுதி முடிவைப் பதிவு செய்வதற்கு முன் களச் சரிபார்ப்புப் பட்டியலை முடிக்கவும்.",
    districtPlaceholder: "மாவட்டம் / தாலுகா / வட்டாரம் (எ.கா., மதுரை வடக்கு)",
    gpsPlaceholder: "GPS / இடக் குறிப்பு (எ.கா., 9.9252° N, 78.1198° E)",
    checkAssetPresent: "சொத்து / இயந்திரம் நேரடியாக உள்ளது",
    checkSerialMatches: "வரிசை எண் / மாதிரி ரசீதுடன் பொருந்துகிறது",
    checkPremisesActive: "தொழில் இடத்தில் செயல்படுகிறது",
    sitePhotoLabel: "கள ஆய்வுப் புகைப்படம் (விருப்பத்திற்குரியது, JPG/PNG/PDF)",
    officialDecisionLabel: "அதிகாரி முடிவு",
    decisionReasonLabel: "முடிவிற்கான காரணம் (கட்டாயம்)",
    decisionReasonPlaceholder: "ஆதாரச் சான்று அல்லது முரண்பாட்டைக் குறிப்பிடவும்...",
    recordDecisionBtn: "முடிவைப் பதிவு செய்க",
    confirmBtn: "உறுதி செய்",
    cancelBtn: "ரத்து செய்",
    auditHistoryHeading: "மாற்ற முடியாத மனித தணிக்கை வரலாறு",

    // Annotations Page
    qaBadge: "தர உறுதி & நடுவர் தீர்ப்பு",
    annotationsTitle: "மனித குறிப்பு & தங்கத் தரவு வரிசை",
    annotationsSub:
      "இயந்திரக் கணிப்புகள் தானாகவே மனித-மதிப்பாய்வு லேபிள்களாக மாற்றப்படாது. மாதிரித் தரவுகள் தனித்தனியாகக் குறிக்கப்படும்.",
    exportCsv: "CSV ஏற்றுமதி",
    exportJson: "JSON ஏற்றுமதி",
    createAnnotationHeading: "கொள்முதல் & பொருத்தக் குறிப்பை உருவாக்கு / திருத்து",
    purchaseDescLabel: "கொள்முதல் விவரம்",
    humanCategoryLabel: "மனித வகைப்பாடு",
    categoryReviewActionLabel: "வகைப்பாடு ஆய்வு நடவடிக்கை",
    humanMatchingDecisionLabel: "மனிதப் பொருத்த முடிவு",
    overrideReasonLabel: "மாற்றக் காரணம் (மாற்றினால் கட்டாயம்)",
    reviewerCommentsLabel: "மதிப்பாய்வாளர் கருத்துகள்",
    saveAnnotationBtn: "குறிப்பைச் சேமிக்கவும்",
    annotationRecordsHeading: "குறிப்புப் பதிவுகள்",
    noAnnotationsYet: "இன்னும் குறிப்புகள் இல்லை. மதிப்பீட்டு விவரத்திலிருந்து சேர்க்கவும் அல்லது மேலே உருவாக்கவும்.",
    confirm2ndReviewBtn: "2வது ஆய்வை உறுதி செய்",
    adjudicateBtn: "இறுதி தங்க லேபிளைத் தீர்மானி",

    // Footer
    footerCol1Title: "LoanTrack — முன்மாதிரி சரிபார்ப்புத் தளம்",
    footerCol1Desc:
      "பட்டுவாடாவுக்குப் பிந்தைய தொழில் கடன் சரிபார்ப்பை டிஜிட்டல் மயமாக்குதல். பயனாளிகள் பில்களைப் பதிவேற்றுவார்கள்; அதிகாரிகள் மையத்தில் ஆய்வு செய்து கள ஆய்வுக்குப் பரிந்துரைப்பார்கள்.",
    footerCol2Title: "ஆளுமை மற்றும் பாதுகாப்பு",
    footerCol2Item1: "இறுதி சரிபார்ப்பு முடிவுகள் அங்கீகரிக்கப்பட்ட மனித அதிகாரிகளிடமே இருக்கும்.",
    footerCol2Item2: "தானியங்கி ML பிரித்தெடுத்தல் அதிகாரி ஆய்வுக்கு மட்டுமே உதவும்.",
    footerCol2Item3: "மாற்ற முடியாத மனித ஆய்வு மற்றும் தணிக்கை வரலாறு உள்ளது.",
    footerCol3Title: "முன்மாதிரி பொறுப்புத் துறப்பு",
    footerCol3Desc:
      "இது செயற்கை மாதிரித் தரவைப் பயன்படுத்தும் முன்மாதிரி தளமாகும். எந்த அரசுத் துறையின் இணைப்பும் அங்கீகாரமும் குறிக்கப்படவில்லை.",
    footerCopyright: "LoanTrack முன்மாதிரி • டிஜிட்டல் கடன் பயன்பாடு சரிபார்ப்புத் தளம் (மாதிரித் தரவு)",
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
      // Ignore storage errors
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

const ENUM_LABELS: Record<string, { en: string; ta: string }> = {
  // Priorities
  PRIORITY_1: { en: "High Priority", ta: "உயர் முன்னுரிமை" },
  PRIORITY_2: { en: "Medium Priority", ta: "நடுத்தர முன்னுரிமை" },
  PRIORITY_3: { en: "Standard Priority", ta: "சாதாரண முன்னுரிமை" },

  // Machine Review Statuses
  POSSIBLE_DUPLICATE_REVIEW: { en: "Possible Duplicate", ta: "இரட்டைப் பில் சந்தேகம்" },
  PURPOSE_MISMATCH_REVIEW: { en: "Purpose Mismatch", ta: "நோக்கம் பொருந்தவில்லை" },
  DOCUMENT_VALIDATION_REVIEW: { en: "Document Check", ta: "ஆவணச் சரிபார்ப்பு" },
  ADDITIONAL_INFORMATION_REQUIRED: { en: "Info Required", ta: "கூடுதல் தகவல் தேவை" },
  NO_IMMEDIATE_REVIEW_FLAG: { en: "No Flag", ta: "குறிப்பு இல்லை" },

  // Human Decisions
  PENDING: { en: "Pending Review", ta: "ஆய்வு நிலுவையில்" },
  VERIFIED: { en: "Verified", ta: "சரிபார்க்கப்பட்டது" },
  ADDITIONAL_INFORMATION_REQUESTED: { en: "Info Requested", ta: "தகவல் கோரப்பட்டது" },
  REJECTED_AFTER_HUMAN_REVIEW: { en: "Rejected", ta: "நிராகரிக்கப்பட்டது" },
  ESCALATED: { en: "Escalated (Field Inspection)", ta: "கள ஆய்வுக்குப் பரிந்துரை" },

  // Matching Statuses
  ALIGNED: { en: "Aligned with Plan", ta: "திட்டத்துடன் பொருந்துகிறது" },
  POSSIBLY_ALIGNED: { en: "Possibly Aligned", ta: "பொருந்த வாய்ப்புள்ளது" },
  NOT_MATCHED_TO_PROVIDED_PLAN: { en: "Not Matched to Plan", ta: "திட்டத்துடன் பொருந்தவில்லை" },
  INSUFFICIENT_INFORMATION: { en: "Insufficient Info", ta: "போதுமான தகவல் இல்லை" },

  // Categories
  machinery_equipment: { en: "Machinery & Equipment", ta: "இயந்திரங்கள் மற்றும் உபகரணங்கள்" },
  raw_materials_inventory: { en: "Raw Materials & Inventory", ta: "மூலப்பொருட்கள் மற்றும் சரக்கு" },
  furniture_fixtures: { en: "Furniture & Fixtures", ta: "தளவாடங்கள்" },
  tools_accessories: { en: "Tools & Accessories", ta: "கருவிகள் மற்றும் துணைப்பொருட்கள்" },
  rent_utilities: { en: "Rent & Utilities", ta: "வாடகை மற்றும் பயன்பாட்டுக் கட்டணம்" },
  transportation_logistics: { en: "Transportation & Logistics", ta: "போக்குவரத்து மற்றும் தளவாடம்" },
  repairs_maintenance: { en: "Repairs & Maintenance", ta: "பழுதுபார்ப்பு மற்றும் பராமரிப்பு" },
  marketing_services: { en: "Marketing & Services", ta: "சந்தைப்படுத்தல் மற்றும் சேவைகள்" },
  other_approved_expenses: { en: "Other Approved Expenses", ta: "பிற அனுமதிக்கப்பட்ட செலவுகள்" },
  unknown_unclear: { en: "Unclear / Unknown", ta: "தெளிவற்றது / தெரியவில்லை" },
};

export function formatEnumLabel(value: string | null | undefined, lang: Lang): string {
  if (!value) return "—";
  const entry = ENUM_LABELS[value];
  if (entry) return entry[lang];
  return value.replaceAll("_", " ");
}
