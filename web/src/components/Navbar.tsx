"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { LogOut } from "lucide-react";
import { GovEmblem, GovUtilityStrip } from "./GovShell";
import { useLanguage } from "@/lib/i18n";

interface NavbarProps {
  user: {
    userId: string;
    displayName: string;
    role: string;
  } | null;
}

export function Navbar({ user }: NavbarProps) {
  const router = useRouter();
  const pathname = usePathname();
  const { t } = useLanguage();

  async function handleLogout() {
    await fetch("/api/auth/logout", { method: "POST" });
    router.push("/");
    router.refresh();
  }

  return (
    <header className="bg-[#0b2545] text-white border-b-4 border-[#7f1d1d] shadow-sm">
      <GovUtilityStrip />
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-3 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-6">
          <Link href="/" className="flex items-center gap-3 text-white group">
            <GovEmblem className="w-10 h-10 shrink-0" />
            <div>
              <div className="flex items-center gap-2">
                <span className="text-lg font-bold tracking-tight">LoanTrack</span>
                <span className="text-[10px] font-semibold uppercase tracking-wider px-1.5 py-0.5 rounded bg-[#7f1d1d] text-[#FBBF24] border border-[#D97706]/50">
                  TN Gov Portal
                </span>
              </div>
              <div className="text-[11px] text-slate-300 leading-tight">
                கடன் பயன்பாடு சரிபார்ப்பு தளம் • Tamil Nadu Loan Utilisation
              </div>
            </div>
          </Link>

          {user && (
            <nav aria-label="Primary navigation" className="flex items-center gap-1.5 text-sm">
              {user.role === "BENEFICIARY" ? (
                <Link
                  href="/beneficiary"
                  className={`px-3 py-1.5 rounded font-medium transition ${
                    pathname?.startsWith("/beneficiary")
                      ? "bg-[#1e40af] text-white border border-blue-400/40"
                      : "text-slate-200 hover:bg-white/10 hover:text-white"
                  }`}
                >
                  {t("navBeneficiary")}
                </Link>
              ) : (
                <>
                  <Link
                    href="/official"
                    className={`px-3 py-1.5 rounded font-medium transition ${
                      pathname?.startsWith("/official")
                        ? "bg-[#1e40af] text-white border border-blue-400/40"
                        : "text-slate-200 hover:bg-white/10 hover:text-white"
                    }`}
                  >
                    {t("navDashboard")}
                  </Link>
                  <Link
                    href="/annotations"
                    className={`px-3 py-1.5 rounded font-medium transition ${
                      pathname?.startsWith("/annotations")
                        ? "bg-[#1e40af] text-white border border-blue-400/40"
                        : "text-slate-200 hover:bg-white/10 hover:text-white"
                    }`}
                  >
                    {t("navAnnotations")}
                  </Link>
                </>
              )}
            </nav>
          )}
        </div>

        {user && (
          <div className="flex items-center gap-3 text-xs sm:text-sm">
            <div className="hidden sm:flex items-center gap-2 bg-[#071930] border border-slate-700 rounded px-2.5 py-1 text-xs">
              <span className="w-2 h-2 rounded-full bg-[#138808]" aria-hidden="true" />
              <span className="text-slate-200 font-medium">{user.displayName}</span>
              <span className="text-slate-400">({user.role})</span>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-100 border border-slate-600 focus:outline-none focus:ring-2 focus:ring-[#FF9933] text-xs font-medium"
            >
              <LogOut className="w-3.5 h-3.5" aria-hidden="true" />
              <span>{t("signOut")}</span>
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
