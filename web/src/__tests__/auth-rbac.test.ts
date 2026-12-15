import { describe, it, expect } from "vitest";
import { signSession, verifySessionToken, revokeSession, verifyCsrfOrigin, shouldUseSecureCookie, hashPassword, verifyPassword, authenticateUser, type SessionUser } from "@/lib/auth";
import { evaluateProxyAccess } from "@/lib/proxy-guard";

describe("Authentication & Server-Side RBAC", () => {
  it("signs, verifies, revokes session tokens and rejects tampering", () => {
    const user: SessionUser = {
      jti: `jti-test-${Date.now()}`,
      userId: "DEMO-BEN-001",
      displayName: "Demo Beneficiary",
      role: "BENEFICIARY",
      beneficiaryRefId: "DEMO-BEN-001",
      exp: Date.now() + 60_000,
    };
    const token = signSession(user);
    const verified = verifySessionToken(token);
    expect(verified?.userId).toBe("DEMO-BEN-001");
    expect(verifySessionToken(token + "tamper")).toBeNull();

    revokeSession(user.jti);
    expect(verifySessionToken(token)).toBeNull();
  });

  it("enforces CSRF origin matching on state-changing requests", () => {
    const goodReq = new Request("http://localhost:3000/api/loantrack/v1/demo/seed", {
      method: "POST",
      headers: { host: "localhost:3000", origin: "http://localhost:3000" },
    });
    const evilReq = new Request("http://localhost:3000/api/loantrack/v1/demo/seed", {
      method: "POST",
      headers: { host: "localhost:3000", origin: "https://evil.example" },
    });
    expect(verifyCsrfOrigin(goodReq)).toBe(true);
    expect(verifyCsrfOrigin(evilReq)).toBe(false);
  });

  it("enforces Secure cookies on all non-localhost hosts and HTTPS localhost, allowing HTTP only on loopback", () => {
    expect(shouldUseSecureCookie(new Request("http://localhost:3000/api/auth/login", { headers: { host: "localhost:3000" } }))).toBe(false);
    expect(shouldUseSecureCookie(new Request("https://localhost:3000/api/auth/login", { headers: { host: "localhost:3000" } }))).toBe(true);
    expect(shouldUseSecureCookie(new Request("http://127.0.0.1:3000/api/auth/login", { headers: { host: "127.0.0.1:3000" } }))).toBe(false);
    expect(shouldUseSecureCookie(new Request("http://[::1]:3000/api/auth/login", { headers: { host: "[::1]:3000" } }))).toBe(false);
    expect(shouldUseSecureCookie(new Request("http://loantrack.gov.in/api/auth/login", { headers: { host: "loantrack.gov.in", "x-forwarded-proto": "http" } }))).toBe(true);
    expect(shouldUseSecureCookie(new Request("https://loantrack.gov.in/api/auth/login", { headers: { host: "loantrack.gov.in" } }))).toBe(true);
  });

  it("isolates beneficiary access from official/annotation/review routes", () => {
    const ben: SessionUser = {
      jti: "jti-ben",
      userId: "DEMO-BEN-001",
      displayName: "Demo Beneficiary",
      role: "BENEFICIARY",
      beneficiaryRefId: "DEMO-BEN-001",
      exp: Date.now() + 60_000,
    };
    expect(evaluateProxyAccess(null, "GET", "v1/projects").allowed).toBe(false);
    expect(evaluateProxyAccess(ben, "GET", "v1/overview").allowed).toBe(false);
    expect(evaluateProxyAccess(ben, "GET", "v1/annotations").allowed).toBe(false);
    expect(evaluateProxyAccess(ben, "POST", "v1/assessments/A-1/review").allowed).toBe(false);
    expect(evaluateProxyAccess(ben, "POST", "v1/demo/seed").allowed).toBe(false);

    const projAccess = evaluateProxyAccess(ben, "GET", "v1/projects");
    expect(projAccess.allowed).toBe(true);
    expect(projAccess.forcedBeneficiaryId).toBe("DEMO-BEN-001");

    expect(evaluateProxyAccess(ben, "GET", "v1/notifications/unread-count").allowed).toBe(true);
    expect(evaluateProxyAccess(ben, "PATCH", "v1/notifications/NTF-1/read").allowed).toBe(true);
    expect(evaluateProxyAccess(ben, "POST", "v1/notifications/read-all").allowed).toBe(true);
    expect(evaluateProxyAccess(ben, "GET", "v1/documents/DOC-1/timeline").allowed).toBe(true);
    expect(evaluateProxyAccess(ben, "GET", "v1/documents/DOC-1/file").allowed).toBe(true);

    const off: SessionUser = {
      userId: "OFF-101",
      displayName: "Official 101",
      role: "OFFICIAL",
      beneficiaryRefId: null,
      exp: Date.now() + 60_000,
    };
    expect(evaluateProxyAccess(off, "GET", "v1/overview").allowed).toBe(true);
    expect(evaluateProxyAccess(off, "POST", "v1/annotations/ANN-1/adjudicate").allowed).toBe(false);

    const adj: SessionUser = { ...off, userId: "ADJ-201", role: "ADJUDICATOR" };
    expect(evaluateProxyAccess(adj, "POST", "v1/annotations/ANN-1/adjudicate").allowed).toBe(true);
  });

  it("hashes and verifies scrypt passwords and authenticates demo & configured users", () => {
    const hashed = hashPassword("secret-pass-123");
    expect(verifyPassword("secret-pass-123", hashed)).toBe(true);
    expect(verifyPassword("wrong-pass", hashed)).toBe(false);

    const insp = authenticateUser("INSP-301", "demo-inspector-password");
    expect(insp?.role).toBe("FIELD_INSPECTOR");
    expect(authenticateUser("INSP-301", "wrong")).toBeNull();
  });
});
