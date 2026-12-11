"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { ShieldCheck, LogOut } from "lucide-react";

interface NavbarProps {
  user: {
    userId: string;
    displayName: string;
    role: string;
  } | null;
}

export function Navbar({ user }: NavbarProps) {
  const router = useRouter();

  async function handleLogout() {
    await fetch("/api/auth/logout", { method: "POST" });
    router.push("/");
    router.refresh();
  }

  return (
    <header className="bg-[#0f1e36] text-white border-b border-slate-800">
      <div className="bg-amber-100 text-amber-950 text-xs font-medium px-4 py-1.5 text-center border-b border-amber-300">
        SYNTHETIC DEMO DATA — NOT REAL BENEFICIARY RECORDS. No government department endorsement or integration is implied.
      </div>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-14 flex items-center justify-between gap-4">
        <div className="flex items-center gap-6">
          <Link href="/" className="flex items-center gap-2 font-semibold tracking-tight text-white">
            <ShieldCheck className="w-5 h-5 text-teal-400" aria-hidden="true" />
            <span>LoanTrack</span>
          </Link>
          {user && (
            <nav aria-label="Primary navigation" className="flex items-center gap-4 text-sm">
              {user.role === "BENEFICIARY" ? (
                <Link href="/beneficiary" className="text-slate-200 hover:text-white px-2 py-1 rounded">
                  Beneficiary Portal
                </Link>
              ) : (
                <>
                  <Link href="/official" className="text-slate-200 hover:text-white px-2 py-1 rounded">
                    Review Dashboard
                  </Link>
                  <Link href="/annotations" className="text-slate-200 hover:text-white px-2 py-1 rounded">
                    Gold Annotation Queue
                  </Link>
                </>
              )}
            </nav>
          )}
        </div>

        {user && (
          <div className="flex items-center gap-3 text-xs sm:text-sm">
            <span className="hidden sm:inline text-slate-300">
              {user.displayName} ({user.role})
            </span>
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-100 border border-slate-600 focus:outline-none focus:ring-2 focus:ring-teal-400"
            >
              <LogOut className="w-3.5 h-3.5" aria-hidden="true" />
              <span>Sign out</span>
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
