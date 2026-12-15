import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { cookies } from "next/headers";

export type UserRole = "BENEFICIARY" | "OFFICIAL" | "ADJUDICATOR" | "FIELD_INSPECTOR";

export interface SessionUser {
  jti: string;
  userId: string;
  displayName: string;
  role: UserRole;
  beneficiaryRefId: string | null;
  exp: number;
}

export const SESSION_COOKIE = "loantrack_session";
const REVOKED_FILE = path.join(os.tmpdir(), "loantrack_revoked_jtis.json");

function loadRevokedJtis(): Set<string> {
  try {
    if (fs.existsSync(REVOKED_FILE)) {
      const parsed = JSON.parse(fs.readFileSync(REVOKED_FILE, "utf8"));
      if (Array.isArray(parsed)) {
        return new Set(parsed.filter((x): x is string => typeof x === "string"));
      }
    }
  } catch {
    // Ignore corrupt/unreadable revocation cache
  }
  return new Set<string>();
}

const revokedJtis = loadRevokedJtis();

export function revokeSession(jti: string | undefined | null): void {
  if (!jti) return;
  revokedJtis.add(jti);
  try {
    const arr = Array.from(revokedJtis).slice(-5000);
    fs.writeFileSync(REVOKED_FILE, JSON.stringify(arr), "utf8");
  } catch {
    // Best-effort persistence in restricted/serverless environments
  }
}

export function hashPassword(password: string, salt?: string): string {
  const s = salt || crypto.randomBytes(16).toString("hex");
  const derived = crypto.scryptSync(password, s, 64).toString("hex");
  return `${s}:${derived}`;
}

export function verifyPassword(password: string, storedHash: string): boolean {
  if (!storedHash.includes(":")) return false;
  const [salt, expectedHex] = storedHash.split(":", 2);
  if (!salt || !expectedHex) return false;
  const derived = crypto.scryptSync(password, salt, 64);
  const expected = Buffer.from(expectedHex, "hex");
  if (derived.length !== expected.length) return false;
  return crypto.timingSafeEqual(derived, expected);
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
  "INSP-301": {
    password: "demo-inspector-password",
    user: {
      userId: "INSP-301",
      displayName: "Field Inspector 301",
      role: "FIELD_INSPECTOR",
      beneficiaryRefId: null,
    },
  },
};

export function authenticateUser(
  userId: string,
  password: string
): Omit<SessionUser, "exp" | "jti"> | null {
  const configuredRaw = process.env.LOANTRACK_USERS_JSON;
  if (configuredRaw) {
    try {
      const configured = JSON.parse(configuredRaw) as Record<
        string,
        { passwordHash: string; user: Omit<SessionUser, "exp" | "jti"> }
      >;
      const rec = configured[userId];
      if (rec && verifyPassword(password, rec.passwordHash)) {
        return rec.user;
      }
    } catch {
      // Ignore malformed LOANTRACK_USERS_JSON
    }
  }

  if (isDemoModeEnabled()) {
    const demo = DEMO_USERS[userId];
    if (demo) {
      const a = Buffer.from(demo.password, "utf8");
      const b = Buffer.from(password, "utf8");
      if (a.length === b.length && crypto.timingSafeEqual(a, b)) {
        return demo.user;
      }
    }
  }
  return null;
}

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
