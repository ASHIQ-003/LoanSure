import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import { LanguageProvider } from "@/lib/i18n";
import "@testing-library/jest-dom";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), refresh: vi.fn() }),
  useParams: () => ({ id: "ASSESS-1" }),
  usePathname: () => "/",
}));

import LoginPage from "@/app/page";
import BeneficiaryPage from "@/app/beneficiary/page";
import OfficialDashboardPage from "@/app/official/page";
import AnnotationsPage from "@/app/annotations/page";

describe("LoanTrack Frontend Workflows", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders login page with synthetic demo notice and role buttons", () => {
    render(React.createElement(LoginPage));
    expect(screen.getAllByText(/SYNTHETIC DEMO DATA/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/Beneficiary Portal/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Verification Official/i).length).toBeGreaterThanOrEqual(1);
  });

  it("renders beneficiary upload guidance and project summary", async () => {
    global.fetch = vi.fn(async (url: RequestInfo | URL) => {
      const u = String(url);
      if (u.includes("/api/auth/session")) {
        return new Response(JSON.stringify({ user: { userId: "DEMO-BEN-001", displayName: "Demo Ben", role: "BENEFICIARY", beneficiaryRefId: "DEMO-BEN-001" } }), { status: 200 });
      }
      if (u.includes("/v1/projects")) {
        return new Response(JSON.stringify({ projects: [{ loan_id: "DEMO-LOAN-001", beneficiary_ref_id: "DEMO-BEN-001", approved_activity: "Tailoring business", sanctioned_amount: 100000, disbursed_amount: 100000, approved_plan: {}, submissions: [] }] }), { status: 200 });
      }
      return new Response(JSON.stringify({ items: [] }), { status: 200 });
    }) as typeof fetch;

    render(React.createElement(BeneficiaryPage));
    await waitFor(() => {
      expect(screen.getByText(/Document Capture Guidance/i)).toBeInTheDocument();
      expect(screen.getAllByText(/₹1,00,000/).length).toBeGreaterThanOrEqual(1);
    });
  });

  it("renders official dashboard overview and review queue", async () => {
    global.fetch = vi.fn(async (url: RequestInfo | URL) => {
      const u = String(url);
      if (u.includes("/api/auth/session")) {
        return new Response(JSON.stringify({ user: { userId: "OFF-101", displayName: "Officer 101", role: "OFFICIAL" } }), { status: 200 });
      }
      if (u.includes("/v1/overview")) {
        return new Response(JSON.stringify({ total_registered_cases: 1, total_assessments: 6, awaiting_review: 5, additional_info_requests: 1, duplicate_reviews: 1, purpose_mismatch_reviews: 1, completed_human_reviews: 1 }), { status: 200 });
      }
      return new Response(JSON.stringify({ total: 1, items: [{ assessment_id: "ASSESS-1", loan_id: "DEMO-LOAN-001", beneficiary_ref_id: "DEMO-BEN-001", document_id: "DEMO-DOC-01", assessment_timestamp: "2026-12-11", review_status: "NO_IMMEDIATE_REVIEW_FLAG", priority: "PRIORITY_3", final_decision: "PENDING" }] }), { status: 200 });
    }) as typeof fetch;

    render(React.createElement(OfficialDashboardPage));
    await waitFor(() => {
      expect(screen.getByText(/Official Verification Dashboard/i)).toBeInTheDocument();
      expect(screen.getByText(/DEMO-DOC-01/)).toBeInTheDocument();
    });
  });

  it("renders gold annotation queue and export controls", async () => {
    global.fetch = vi.fn(async (url: RequestInfo | URL) => {
      const u = String(url);
      if (u.includes("/api/auth/session")) {
        return new Response(JSON.stringify({ user: { userId: "ADJ-201", displayName: "Adjudicator", role: "ADJUDICATOR" } }), { status: 200 });
      }
      return new Response(JSON.stringify({ annotations: [] }), { status: 200 });
    }) as typeof fetch;

    render(React.createElement(LanguageProvider, null, React.createElement(AnnotationsPage)));
    await waitFor(() => {
      expect(screen.getByText(/Human Annotation & Gold Dataset Queue/i)).toBeInTheDocument();
      expect(screen.getByText(/Export CSV/i)).toBeInTheDocument();
    });
  });

  it("switches entire login page UI to Tamil when தமிழ் is clicked", () => {
    window.localStorage.clear();
    render(React.createElement(LanguageProvider, null, React.createElement(LoginPage)));
    const tamilBtn = screen.getByRole("button", { name: "தமிழ்" });
    fireEvent.click(tamilBtn);
    expect(screen.getByText(/டிஜிட்டல் கடன் பயன்பாடு கண்காணிப்பு மற்றும் சரிபார்ப்பு/i)).toBeInTheDocument();
    expect(screen.getByText(/முழுமையான சரிபார்ப்புச் செயல்முறை/i)).toBeInTheDocument();
    expect(screen.getByText(/பயனாளி அணுகல்/i)).toBeInTheDocument();
    expect(screen.getByText(/துறை அதிகாரி/i)).toBeInTheDocument();
  });

  it("renders LoanSure branding and Take Photo / Choose File options on beneficiary portal", async () => {
    window.localStorage.clear();
    global.fetch = vi.fn(async (url: RequestInfo | URL) => {
      const u = String(url);
      if (u.includes("/api/auth/session")) {
        return new Response(JSON.stringify({ user: { userId: "DEMO-BEN-001", displayName: "Demo Ben", role: "BENEFICIARY", beneficiaryRefId: "DEMO-BEN-001" } }), { status: 200 });
      }
      if (u.includes("/v1/projects")) {
        return new Response(JSON.stringify({ projects: [{ loan_id: "DEMO-LOAN-001", beneficiary_ref_id: "DEMO-BEN-001", approved_activity: "Tailoring business", sanctioned_amount: 100000, disbursed_amount: 100000, approved_plan: {}, submissions: [] }] }), { status: 200 });
      }
      return new Response(JSON.stringify({ items: [] }), { status: 200 });
    }) as typeof fetch;

    const stopSpy = vi.fn();
    const getUserMediaMock = vi.fn().mockResolvedValue({
      getTracks: () => [{ stop: stopSpy }],
    });
    Object.defineProperty(navigator, "mediaDevices", {
      value: { getUserMedia: getUserMediaMock },
      configurable: true,
    });

    render(React.createElement(LanguageProvider, null, React.createElement(BeneficiaryPage)));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /Take Photo/i })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /Choose File/i })).toBeInTheDocument();
    });
    expect(screen.getAllByText(/LoanSure/i).length).toBeGreaterThanOrEqual(1);

    fireEvent.click(screen.getByRole("button", { name: /Take Photo/i }));
    await waitFor(() => {
      expect(screen.getByText(/Capture Invoice \/ Receipt/i)).toBeInTheDocument();
      expect(getUserMediaMock).toHaveBeenCalledWith(
        expect.objectContaining({
          video: expect.objectContaining({ facingMode: { ideal: "environment" } }),
          audio: false,
        })
      );
    });

    fireEvent.click(screen.getByRole("button", { name: /^Cancel$/i }));
    await waitFor(() => {
      expect(stopSpy).toHaveBeenCalled();
    });
  });

  it("handles camera permission denial gracefully", async () => {
    global.fetch = vi.fn(async (url: RequestInfo | URL) => {
      const u = String(url);
      if (u.includes("/api/auth/session")) {
        return new Response(JSON.stringify({ user: { userId: "DEMO-BEN-001", displayName: "Demo Ben", role: "BENEFICIARY", beneficiaryRefId: "DEMO-BEN-001" } }), { status: 200 });
      }
      if (u.includes("/v1/projects")) {
        return new Response(JSON.stringify({ projects: [{ loan_id: "DEMO-LOAN-001", beneficiary_ref_id: "DEMO-BEN-001", approved_activity: "Tailoring business", sanctioned_amount: 100000, disbursed_amount: 100000, approved_plan: {}, submissions: [] }] }), { status: 200 });
      }
      return new Response(JSON.stringify({ items: [] }), { status: 200 });
    }) as typeof fetch;

    const deniedErr = new DOMException("Permission denied", "NotAllowedError");
    Object.defineProperty(navigator, "mediaDevices", {
      value: { getUserMedia: vi.fn().mockRejectedValue(deniedErr) },
      configurable: true,
    });

    render(React.createElement(LanguageProvider, null, React.createElement(BeneficiaryPage)));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /Take Photo/i })).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: /Take Photo/i }));
    await waitFor(() => {
      expect(screen.getByText(/Camera permission was denied/i)).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /Choose File Instead/i })).toBeInTheDocument();
    });
  });
});
