import crypto from "node:crypto";
import { NextRequest, NextResponse } from "next/server";
import { SESSION_COOKIE, authenticateUser, isDemoModeEnabled, shouldUseSecureCookie, signSession } from "@/lib/auth";

export async function POST(req: NextRequest) {
  const body = await req.json().catch(() => ({}));
  const userId = String(body.userId || "").trim();
  const password = String(body.password || "");

  if (!isDemoModeEnabled() && !process.env.LOANTRACK_USERS_JSON) {
    return NextResponse.json({ error: "Demo login is disabled in production mode." }, { status: 403 });
  }

  const user = authenticateUser(userId, password);
  if (!user) {
    return NextResponse.json({ error: "Invalid credentials." }, { status: 401 });
  }

  const session = {
    ...user,
    jti: crypto.randomUUID(),
    exp: Date.now() + 8 * 60 * 60 * 1000,
  };
  const token = signSession(session);
  const res = NextResponse.json({ user: session });
  res.cookies.set(SESSION_COOKIE, token, {
    httpOnly: true,
    sameSite: "lax",
    secure: shouldUseSecureCookie(req),
    path: "/",
    maxAge: 8 * 60 * 60,
  });
  return res;
}
