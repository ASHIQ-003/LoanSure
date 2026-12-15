import type { SessionUser } from "./auth";

export interface GuardResult {
  allowed: boolean;
  status?: number;
  error?: string;
  forcedBeneficiaryId?: string;
}

/** Enforce server-side role-based access control before proxying to FastAPI. */
export function evaluateProxyAccess(user: SessionUser | null, method: string, apiPath: string): GuardResult {
  if (!user) {
    return { allowed: false, status: 401, error: "Authentication required." };
  }

  const normalized = apiPath.replace(/^\/+/, "");

  // Health is allowed for authenticated users
  if (normalized === "health") {
    return { allowed: true };
  }

  if (user.role === "BENEFICIARY") {
    const benId = user.beneficiaryRefId;
    if (!benId) {
      return { allowed: false, status: 403, error: "Beneficiary reference missing." };
    }
    // Beneficiaries cannot access official overview, review decisions, annotations, or demo seeding
    if (
      normalized.startsWith("v1/overview") ||
      normalized.startsWith("v1/annotations") ||
      normalized.startsWith("v1/demo") ||
      normalized.startsWith("v1/models") ||
      normalized.endsWith("/review")
    ) {
      return { allowed: false, status: 403, error: "Official authorization required." };
    }
    if (
      (method === "GET" &&
        (normalized.startsWith("v1/projects") ||
          normalized.startsWith("v1/assessments") ||
          normalized.startsWith("v1/notifications") ||
          /^v1\/documents\/[^/]+\/(timeline|file)$/.test(normalized))) ||
      (method === "PATCH" && /^v1\/notifications\/[^/]+\/read$/.test(normalized)) ||
      (method === "POST" &&
        (normalized === "v1/documents/analyze" ||
          normalized === "v1/submissions/respond" ||
          normalized === "v1/notifications/read-all"))
    ) {
      return { allowed: true, forcedBeneficiaryId: benId };
    }
    return { allowed: false, status: 403, error: "Access restricted for beneficiary role." };
  }

  // OFFICIAL / ADJUDICATOR
  if (normalized.endsWith("/adjudicate") && user.role !== "ADJUDICATOR") {
    return { allowed: false, status: 403, error: "Adjudicator role required." };
  }

  return { allowed: true };
}
