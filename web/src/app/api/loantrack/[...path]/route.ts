import { NextRequest, NextResponse } from "next/server";
import { getCurrentSession, verifyCsrfOrigin } from "@/lib/auth";
import { evaluateProxyAccess } from "@/lib/proxy-guard";

function getBackendUrl(): string {
  return (process.env.LOANTRACK_API_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");
}

function getApiKey(): string {
  return process.env.LOANTRACK_API_KEY || "loantrack-dev-key";
}

function sanitizeForBeneficiary(data: Record<string, unknown>) {
  // Never expose internal priority or fraud-adjacent review labels to beneficiaries
  const { priority: _p, duplicate_signals: _d, ...rest } = data;
  return {
    ...rest,
    beneficiary_notice: "Submitted for verification. Official review determines final eligibility.",
  };
}

async function handleProxy(req: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  if (!verifyCsrfOrigin(req)) {
    return NextResponse.json({ error: "CSRF origin check failed." }, { status: 403 });
  }
  const { path } = await context.params;
  const apiPath = path.join("/");
  const session = await getCurrentSession();
  const guard = evaluateProxyAccess(session, req.method, apiPath);

  if (!guard.allowed) {
    return NextResponse.json({ error: guard.error || "Forbidden" }, { status: guard.status || 403 });
  }

  const url = new URL(`${getBackendUrl()}/${apiPath}`);
  req.nextUrl.searchParams.forEach((v, k) => url.searchParams.set(k, v));

  if (guard.forcedBeneficiaryId && req.method === "GET") {
    url.searchParams.set("beneficiary_ref_id", guard.forcedBeneficiaryId);
  }

  const headers = new Headers();
  headers.set("X-API-Key", getApiKey());

  let body: BodyInit | undefined = undefined;
  if (req.method === "POST") {
    const ctype = req.headers.get("content-type") || "";
    if (ctype.includes("multipart/form-data")) {
      const fd = await req.formData();
      if (guard.forcedBeneficiaryId) {
        fd.set("beneficiary_ref_id", guard.forcedBeneficiaryId);
      }
      body = fd;
    } else {
      const jsonBody = await req.json().catch(() => ({})) as Record<string, unknown>;
      // Enforce server-side identity for official reviews and annotations
      if (apiPath.endsWith("/review") && session) {
        jsonBody.reviewer_id = session.userId;
      }
      if (apiPath === "v1/annotations" && session) {
        jsonBody.reviewer_id = session.userId;
      }
      if (apiPath.endsWith("/second-review") && session) {
        jsonBody.second_reviewer_id = session.userId;
      }
      if (apiPath.endsWith("/adjudicate") && session) {
        jsonBody.adjudicator_id = session.userId;
      }
      headers.set("Content-Type", "application/json");
      body = JSON.stringify(jsonBody);
    }
  }

  try {
    const upstream = await fetch(url.toString(), {
      method: req.method,
      headers,
      body,
      cache: "no-store",
    });

    const outType = upstream.headers.get("content-type") || "";
    if (outType.includes("image/") || outType.includes("application/pdf") || outType.includes("text/csv")) {
      const buf = await upstream.arrayBuffer();
      return new NextResponse(buf, {
        status: upstream.status,
        headers: { "Content-Type": outType },
      });
    }

    const payload = await upstream.json().catch(() => ({ error: "Invalid upstream response" }));
    if (upstream.ok && session?.role === "BENEFICIARY" && payload && typeof payload === "object") {
      if (apiPath.startsWith("v1/assessments/") || apiPath === "v1/documents/analyze") {
        return NextResponse.json(sanitizeForBeneficiary(payload as Record<string, unknown>), { status: upstream.status });
      }
    }
    return NextResponse.json(payload, { status: upstream.status });
  } catch (err) {
    return NextResponse.json({ error: `Backend unreachable: ${String(err)}` }, { status: 502 });
  }
}

export async function GET(req: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  return handleProxy(req, context);
}

export async function POST(req: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  return handleProxy(req, context);
}
