import crypto from "node:crypto";
import { cookies } from "next/headers";

export type UserRole = "BENEFICIARY" | "OFFICIAL" | "ADJUDICATOR";

export interface SessionUser {
  jti: string;
  userId: string;
  displayName: string;
  role: UserRole;
  beneficiaryRefId: string | null;
  exp: number;
}

export const SESSION_COOKIE = "loantrack_session";
const revokedJtis = new Set<string>();

export function revokeSession(jti: string | undefined | null): void {
  if (jti) revokedJtis.add(jti);
}

export function isDemoModeEnabled(): boolean {
  return process.env.LOANTRACK_DEMO_MODE !== "false";
}

export function verifyCsrfOrigin(req: Request): boolean {
  if (req.method === "GET" || req.method === "HEAD") return true;
  const host = req.headers.get("host") || "";
  const origin = req.headers.get("origin");
  const referer = req.headers.get("referer");
  if (!origin && !referer) return true; // Same-origin/non-browser API client
  const target = origin || referer || "";
  try {
    const parsed = new URL(target);
    return parsed.host === host;
  } catch {
    return false;
  }
}

function extractHostname(hostHeader: string | null, reqUrl: string): string {
  const raw = (hostHeader || "").trim().toLowerCase();
  if (raw) {
    if (raw.startsWith("[")) {
      const end = raw.indexOf("]");
      if (end > 1) return raw.slice(1, end);
    }
    return raw.split(":")[0];
  }
  try {
    return new URL(reqUrl).hostname.toLowerCase().replace(/^\[|\]$/g, "");
  } catch {
    return "";
  }
}

/** Allow non-Secure cookie ONLY on explicit HTTP loopback (localhost, 127.0.0.1, ::1). */
export function shouldUseSecureCookie(req: Request): boolean {
  const hostname = extractHostname(req.headers.get("host"), req.url);
  const isLoopback = hostname === "localhost" || hostname === "127.0.0.1" || hostname === "::1";
  if (!isLoopback) {
    return true;
  }
  try {
    return new URL(req.url).protocol === "https:";
  } catch {
    return true;
  }
}

function getSecret(): string {
  return process.env.SESSION_SECRET || "loantrack-dev-session-secret-change-in-prod";
}

export const DEMO_USERS: Record<string, { password: string; user: Omit<SessionUser, "exp" | "jti"> }> = {
  "DEMO-BEN-001": {
    password: "demo-ben-password",
    user: {
      userId: "DEMO-BEN-001",
      displayName: "Beneficiary Demo (Tailoring)",
      role: "BENEFICIARY",
      beneficiaryRefId: "DEMO-BEN-001",
    },
  },
  "OFF-101": {
    password: "demo-official-password",
    user: {
      userId: "OFF-101",
      displayName: "Verification Officer 101",
      role: "OFFICIAL",
      beneficiaryRefId: null,
    },
  },
  "ADJ-201": {
    password: "demo-adjudicator-password",
    user: {
      userId: "ADJ-201",
      displayName: "Senior Adjudicator 201",
      role: "ADJUDICATOR",
      beneficiaryRefId: null,
    },
  },
};

export function signSession(payload: SessionUser): string {
  const data = Buffer.from(JSON.stringify(payload), "utf8").toString("base64url");
  const sig = crypto.createHmac("sha256", getSecret()).update(data).digest("base64url");
  return `${data}.${sig}`;
}

export function verifySessionToken(token: string | undefined | null): SessionUser | null {
  if (!token || !token.includes(".")) return null;
  const [data, sig] = token.split(".", 2);
  const expected = crypto.createHmac("sha256", getSecret()).update(data).digest("base64url");
  const a = Buffer.from(sig);
  const b = Buffer.from(expected);
  if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) return null;
  try {
    const parsed = JSON.parse(Buffer.from(data, "base64url").toString("utf8")) as SessionUser;
    if (!parsed.exp || Date.now() > parsed.exp) return null;
    if (parsed.jti && revokedJtis.has(parsed.jti)) return null;
    return parsed;
  } catch {
    return null;
  }
}

export async function getCurrentSession(): Promise<SessionUser | null> {
  const cookieStore = await cookies();
  return verifySessionToken(cookieStore.get(SESSION_COOKIE)?.value);
}
