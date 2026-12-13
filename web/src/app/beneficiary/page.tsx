"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Navbar } from "@/components/Navbar";
import { Upload, CheckCircle2, AlertTriangle, FileText, Camera, Send, Clock } from "lucide-react";

interface TimelineEvent {
  event_id: string;
  event_type: string;
  stage: string;
  status: string;
  summary: string;
  created_at: string;
}

interface Project {
  loan_id: string;
  beneficiary_ref_id: string;
  approved_activity: string;
  sanctioned_amount: number;
  disbursed_amount?: number;
  approved_plan: Record<string, unknown>;
  submissions: Array<{
    submission_id: string;
    document_id: string;
    assessment_id?: string;
    submission_type: string;
    filename?: string;
    notes?: string;
    submitted_at: string;
  }>;
}

interface BeneficiaryAssessment {
  assessment_id: string;
  document_id: string;
  review_status: string;
  final_decision: string;
  warnings: string[];
  recommended_action: string;
  extraction_results: {
    supplier?: { name?: { value?: string } };
    invoice?: { number?: { value?: string }; date?: { value?: string } };
    financial_summary?: { grand_total?: { value?: number } };
    line_items?: Array<{ description: string; quantity?: number; line_total?: number }>;
  };
}

export default function BeneficiaryPage() {
  const router = useRouter();
  const [user, setUser] = useState<{ userId: string; displayName: string; role: string; beneficiaryRefId: string | null } | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [assessments, setAssessments] = useState<BeneficiaryAssessment[]>([]);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadResult, setUploadResult] = useState<BeneficiaryAssessment | null>(null);
  const [uploadError, setUploadError] = useState("");
  const [respondDocId, setRespondDocId] = useState("");
  const [respondType, setRespondType] = useState<"RESUBMISSION" | "ADDITIONAL_DOCUMENT" | "EXPLANATION">("RESUBMISSION");
  const [respondNotes, setRespondNotes] = useState("");
  const [respondFile, setRespondFile] = useState<File | null>(null);
  const [respondStatus, setRespondStatus] = useState("");
  const [timelineDocId, setTimelineDocId] = useState<string | null>(null);
  const [timelineEvents, setTimelineEvents] = useState<TimelineEvent[]>([]);

  async function viewTimeline(docId: string) {
    setTimelineDocId(docId);
    const res = await fetch(`/api/loantrack/v1/documents/${docId}/timeline`);
    if (res.ok) {
      const data = await res.json();
      setTimelineEvents(Array.isArray(data?.events) ? data.events : []);
    } else {
      setTimelineEvents([]);
    }
  }

  async function loadData() {
    const sRes = await fetch("/api/auth/session");
    if (!sRes.ok) {
      router.push("/");
      return;
    }
    const sData = await sRes.json();
    setUser(sData.user);

    const [pRes, aRes] = await Promise.all([
      fetch("/api/loantrack/v1/projects"),
      fetch("/api/loantrack/v1/assessments?limit=50"),
    ]);
    if (pRes.ok) {
      const pJson = await pRes.json();
      setProjects(pJson.projects || []);
    }
    if (aRes.ok) {
      const aJson = await aRes.json();
      setAssessments(aJson.items || []);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  const activeProject = projects[0];
  const outstandingRequests = assessments.filter(
    (a) => a.final_decision === "ADDITIONAL_INFORMATION_REQUESTED" || a.review_status === "ADDITIONAL_INFORMATION_REQUIRED"
  );

  async function handleUpload(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedFile || !activeProject) return;
    setUploading(true);
    setUploadError("");
    setUploadResult(null);
    setUploadProgress(25);

    const fd = new FormData();
    fd.append("file", selectedFile);
    fd.append("loan_id", activeProject.loan_id);
    fd.append("approved_plan_json", JSON.stringify(activeProject.approved_plan));

    try {
      setUploadProgress(60);
      const res = await fetch("/api/loantrack/v1/documents/analyze", {
        method: "POST",
        body: fd,
      });
      const data = await res.json();
      setUploadProgress(100);
      if (!res.ok) {
        setUploadError(data.error || data.detail || "Upload failed. Please check the file format and try again.");
      } else {
        setUploadResult(data);
        setSelectedFile(null);
        await loadData();
      }
    } catch {
      setUploadError("Network error while uploading document.");
    } finally {
      setUploading(false);
    }
  }

  async function handleRespond(e: React.FormEvent) {
    e.preventDefault();
    if (!activeProject || !user) return;
    setRespondStatus("");
    const fd = new FormData();
    fd.append("loan_id", activeProject.loan_id);
    fd.append("beneficiary_ref_id", user.beneficiaryRefId || user.userId);
    fd.append("parent_submission_id", respondDocId);
    fd.append("submission_type", respondType);
    fd.append("notes", respondNotes);
    if (respondFile) {
      fd.append("file", respondFile);
    }
    const res = await fetch("/api/loantrack/v1/submissions/respond", { method: "POST", body: fd });
    if (res.ok) {
      setRespondStatus("Additional evidence recorded. Your original submission remains preserved.");
      setRespondNotes("");
      setRespondFile(null);
      await loadData();
    } else {
      setRespondStatus("Failed to record response. Please try again.");
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      <Navbar user={user} />
      <main className="max-w-5xl w-full mx-auto px-4 sm:px-6 py-6 space-y-6">
        <section aria-labelledby="proj-heading" className="bg-white border border-slate-200 rounded-lg p-5 shadow-xs">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <p className="text-xs font-medium text-teal-700 uppercase tracking-wide">Beneficiary Reference</p>
              <h1 id="proj-heading" className="text-xl font-bold text-slate-900 mt-0.5">
                {user?.beneficiaryRefId || user?.userId || "Loading..."}
              </h1>
              <p className="text-sm text-slate-600 mt-1">
                {activeProject ? `Approved Activity: ${activeProject.approved_activity}` : "No registered loan project loaded yet."}
              </p>
            </div>
            {activeProject && (
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-sm">
                <div className="bg-slate-50 border border-slate-200 rounded p-3">
                  <div className="text-xs text-slate-500">Sanctioned Amount</div>
                  <div className="font-semibold text-slate-900">₹{activeProject.sanctioned_amount.toLocaleString("en-IN")}</div>
                </div>
                <div className="bg-slate-50 border border-slate-200 rounded p-3">
                  <div className="text-xs text-slate-500">Disbursed Amount</div>
                  <div className="font-semibold text-slate-900">
                    {activeProject.disbursed_amount != null ? `₹${activeProject.disbursed_amount.toLocaleString("en-IN")}` : "Not recorded"}
                  </div>
                </div>
                <div className="bg-slate-50 border border-slate-200 rounded p-3 col-span-2 sm:col-span-1">
                  <div className="text-xs text-slate-500">Submitted Evidence</div>
                  <div className="font-semibold text-slate-900">{assessments.length} document(s)</div>
                </div>
              </div>
            )}
          </div>
        </section>

        <div className="grid md:grid-cols-2 gap-6">
          <section aria-labelledby="upload-heading" className="bg-white border border-slate-200 rounded-lg p-5 shadow-xs space-y-4">
            <h2 id="upload-heading" className="text-base font-semibold text-slate-900 flex items-center gap-2">
              <Upload className="w-4 h-4 text-teal-700" aria-hidden="true" />
              <span>Upload Purchase Evidence</span>
            </h2>
            <div className="bg-slate-50 border border-slate-200 rounded p-3 text-xs text-slate-700 space-y-1">
              <div className="font-medium flex items-center gap-1.5 text-slate-900">
                <Camera className="w-3.5 h-3.5 text-teal-700" aria-hidden="true" />
                <span>Document Capture Guidance</span>
              </div>
              <ul className="list-disc pl-4 space-y-0.5">
                <li>Ensure the entire receipt and all four corners are visible.</li>
                <li>Avoid flash glare and hold the camera steady.</li>
                <li>Improve lighting and retake unclear photographs.</li>
                <li>Supported formats: JPG, JPEG, PNG, PDF.</li>
              </ul>
            </div>

            <form onSubmit={handleUpload} className="space-y-3">
              <div>
                <label htmlFor="invoice-file" className="block text-xs font-medium text-slate-700 mb-1">
                  Select Invoice or Receipt File
                </label>
                <input
                  id="invoice-file"
                  type="file"
                  accept=".jpg,.jpeg,.png,.pdf"
                  onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                  className="block w-full text-sm text-slate-700 file:mr-3 file:py-2 file:px-3 file:rounded file:border file:border-slate-300 file:text-xs file:font-medium file:bg-slate-100 hover:file:bg-slate-200"
                />
              </div>
              {selectedFile && (
                <div className="text-xs text-slate-600 bg-slate-50 px-3 py-2 rounded border border-slate-200">
                  Selected: <span className="font-medium">{selectedFile.name}</span> ({(selectedFile.size / 1024).toFixed(1)} KB)
                </div>
              )}
              {uploading && (
                <div aria-live="polite" className="space-y-1">
                  <div className="text-xs text-teal-800">Processing evidence ({uploadProgress}%)...</div>
                  <div className="w-full bg-slate-200 h-2 rounded overflow-hidden">
                    <div className="bg-teal-700 h-2 transition-all" style={{ width: `${uploadProgress}%` }} />
                  </div>
                </div>
              )}
              {uploadError && (
                <div role="alert" className="text-xs text-red-700 bg-red-50 border border-red-200 rounded p-2.5">
                  {uploadError}
                </div>
              )}
              <button
                type="submit"
                disabled={!selectedFile || uploading || !activeProject}
                className="w-full py-2 px-4 bg-[#0f1e36] hover:bg-slate-800 text-white text-sm font-medium rounded disabled:opacity-50"
              >
                {uploading ? "Uploading & Extracting..." : "Submit Evidence"}
              </button>
            </form>

            {uploadResult && (
              <div className="border border-teal-200 bg-teal-50/50 rounded p-3 text-xs space-y-2">
                <div className="font-semibold text-teal-900 flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-teal-700" aria-hidden="true" />
                  <span>Submission Recorded ({uploadResult.document_id})</span>
                </div>
                <div>Vendor: {uploadResult.extraction_results?.supplier?.name?.value || "Not detected"}</div>
                <div>Grand Total: ₹{uploadResult.extraction_results?.financial_summary?.grand_total?.value ?? "—"}</div>
                {uploadResult.warnings?.length > 0 && (
                  <div className="text-amber-900 bg-amber-50 border border-amber-200 rounded p-2">
                    Quality / Document Notes: {uploadResult.warnings.join(", ")}
                  </div>
                )}
              </div>
            )}
          </section>

          <section aria-labelledby="respond-heading" className="bg-white border border-slate-200 rounded-lg p-5 shadow-xs space-y-4">
            <h2 id="respond-heading" className="text-base font-semibold text-slate-900 flex items-center gap-2">
              <Send className="w-4 h-4 text-teal-700" aria-hidden="true" />
              <span>Respond to Document Requests ({outstandingRequests.length})</span>
            </h2>
            {outstandingRequests.length > 0 ? (
              <div className="space-y-2">
                {outstandingRequests.map((req) => (
                  <div key={req.assessment_id} className="text-xs bg-amber-50 border border-amber-200 rounded p-2.5 flex items-start justify-between gap-2">
                    <div>
                      <div className="font-medium text-amber-950">{req.document_id}</div>
                      <div className="text-amber-900">Status: Additional documentation or clearer image requested</div>
                    </div>
                    <button
                      type="button"
                      onClick={() => setRespondDocId(req.document_id)}
                      className="px-2 py-1 bg-white border border-amber-300 rounded text-amber-950 hover:bg-amber-100"
                    >
                      Select
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-slate-600">No outstanding official requests. You may still submit supporting explanations below.</p>
            )}

            <form onSubmit={handleRespond} className="space-y-3">
              <div>
                <label htmlFor="resp-type" className="block text-xs font-medium text-slate-700 mb-1">Response Type</label>
                <select
                  id="resp-type"
                  value={respondType}
                  onChange={(e) => setRespondType(e.target.value as "RESUBMISSION" | "ADDITIONAL_DOCUMENT" | "EXPLANATION")}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded"
                >
                  <option value="RESUBMISSION">Corrected Photograph / Resubmission</option>
                  <option value="ADDITIONAL_DOCUMENT">Additional Invoice / Supporting Document</option>
                  <option value="EXPLANATION">Supporting Explanation</option>
                </select>
              </div>
              <div>
                <label htmlFor="resp-ref" className="block text-xs font-medium text-slate-700 mb-1">Reference Document ID (optional)</label>
                <input
                  id="resp-ref"
                  value={respondDocId}
                  onChange={(e) => setRespondDocId(e.target.value)}
                  placeholder="e.g., DEMO-DOC-05"
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded"
                />
              </div>
              <div>
                <label htmlFor="resp-notes" className="block text-xs font-medium text-slate-700 mb-1">Explanation / Details</label>
                <textarea
                  id="resp-notes"
                  rows={2}
                  value={respondNotes}
                  onChange={(e) => setRespondNotes(e.target.value)}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded"
                  required
                />
              </div>
              <div>
                <label htmlFor="resp-file" className="block text-xs font-medium text-slate-700 mb-1">Attach File (optional)</label>
                <input
                  id="resp-file"
                  type="file"
                  accept=".jpg,.jpeg,.png,.pdf"
                  onChange={(e) => setRespondFile(e.target.files?.[0] || null)}
                  className="block w-full text-xs text-slate-700"
                />
              </div>
              {respondStatus && <p className="text-xs text-teal-800 bg-teal-50 border border-teal-200 rounded p-2">{respondStatus}</p>}
              <button
                type="submit"
                disabled={!activeProject}
                className="w-full py-2 px-4 bg-teal-700 hover:bg-teal-800 text-white text-sm font-medium rounded disabled:opacity-50"
              >
                Submit Response
              </button>
            </form>
          </section>
        </div>

        <section aria-labelledby="history-heading" className="bg-white border border-slate-200 rounded-lg p-5 shadow-xs">
          <h2 id="history-heading" className="text-base font-semibold text-slate-900 mb-3 flex items-center gap-2">
            <FileText className="w-4 h-4 text-teal-700" aria-hidden="true" />
            <span>Submitted Purchase Evidence ({assessments.length})</span>
          </h2>
          {assessments.length === 0 ? (
            <p className="text-sm text-slate-600">No submissions recorded yet.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm border-collapse">
                <thead>
                  <tr className="border-b border-slate-200 text-xs text-slate-500 uppercase">
                    <th className="py-2 pr-4">Document</th>
                    <th className="py-2 pr-4">Vendor</th>
                    <th className="py-2 pr-4">Items Extracted</th>
                    <th className="py-2 pr-4">Total</th>
                    <th className="py-2 pr-4">Status</th>
                    <th className="py-2 text-right">Timeline</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {assessments.map((a) => (
                    <tr key={a.assessment_id}>
                      <td className="py-2.5 pr-4 font-medium text-slate-900">{a.document_id}</td>
                      <td className="py-2.5 pr-4 text-slate-700">{a.extraction_results?.supplier?.name?.value || "Not detected"}</td>
                      <td className="py-2.5 pr-4 text-slate-700">
                        {(a.extraction_results?.line_items || []).map((li) => li.description).join(", ") || "—"}
                      </td>
                      <td className="py-2.5 pr-4 text-slate-900">
                        {a.extraction_results?.financial_summary?.grand_total?.value != null
                          ? `₹${a.extraction_results.financial_summary.grand_total.value.toLocaleString("en-IN")}`
                          : "—"}
                      </td>
                      <td className="py-2.5 pr-4">
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium bg-slate-100 text-slate-800">
                          {a.final_decision === "ADDITIONAL_INFORMATION_REQUESTED" && <AlertTriangle className="w-3 h-3 text-amber-600" aria-hidden="true" />}
                          {a.final_decision === "PENDING" ? "Under Official Review" : a.final_decision.replaceAll("_", " ")}
                        </span>
                      </td>
                      <td className="py-2.5 text-right">
                        <button
                          type="button"
                          onClick={() => viewTimeline(a.document_id)}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded border border-slate-300 hover:bg-slate-100 text-xs text-slate-700"
                        >
                          <Clock className="w-3 h-3" aria-hidden="true" /> Timeline
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {timelineDocId && (
            <div className="mt-4 border-t border-slate-200 pt-4 space-y-2">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-800">
                <span>Processing &amp; Review Timeline ({timelineDocId})</span>
                <button type="button" onClick={() => setTimelineDocId(null)} className="text-slate-500 hover:text-slate-800">
                  Close
                </button>
              </div>
              {timelineEvents.length === 0 ? (
                <p className="text-xs text-slate-500">No timeline events recorded yet.</p>
              ) : (
                <ul className="space-y-1.5">
                  {timelineEvents.map((ev) => (
                    <li key={ev.event_id} className="text-xs bg-slate-50 border border-slate-200 rounded p-2 flex flex-wrap justify-between gap-2">
                      <div>
                        <span className="font-semibold text-slate-900">[{ev.stage}]</span> {ev.summary}
                      </div>
                      <span className="text-slate-500">{new Date(ev.created_at).toLocaleString()}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
