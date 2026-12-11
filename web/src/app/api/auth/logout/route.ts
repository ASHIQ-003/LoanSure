import { NextResponse } from "next/server";
import { SESSION_COOKIE, getCurrentSession, revokeSession } from "@/lib/auth";

export async function POST() {
  const user = await getCurrentSession();
  if (user?.jti) {
    revokeSession(user.jti);
  }
  const res = NextResponse.json({ ok: true });
  res.cookies.delete(SESSION_COOKIE);
  return res;
}
