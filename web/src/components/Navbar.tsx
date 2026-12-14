"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { LogOut } from "lucide-react";
import { GovMasthead, GovNoticeStrip, GovUtilityStrip } from "./GovShell";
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
    <header>
      <GovUtilityStrip />
      <GovMasthead
        rightSlot={
          user ? (
            <div className="flex items-center gap-3 text-xs">
              <div className="text-right">
                <div className="font-bold text-[#003366]">{user.displayName}</div>
                <div className="text-[11px] text-slate-600">
                  ID: {user.userId} • Role: <span className="font-semibold text-[#7F1D1D]">{user.role}</span>
                </div>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xs bg-[#7F1D1D] hover:bg-[#991b1b] text-white text-xs font-semibold focus:outline-none focus:ring-2 focus:ring-[#003366]"
              >
                <LogOut className="w-3.5 h-3.5" aria-hidden="true" />
                <span>{t("signOut")}</span>
              </button>
            </div>
          ) : undefined
        }
      />
      <nav aria-label="Primary navigation" className="bg-[#003366] text-white border-b-2 border-[#D97706]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-wrap items-center gap-1 text-xs sm:text-sm">
          <Link
            href="/"
            className={`px-4 py-2.5 font-medium border-r border-blue-900/60 transition ${
              pathname === "/" ? "bg-[#002244] text-[#FBBF24]" : "hover:bg-[#004080]"
            }`}
          >
            Home
          </Link>
          {user && user.role === "BENEFICIARY" && (
            <Link
              href="/beneficiary"
              className={`px-4 py-2.5 font-medium border-r border-blue-900/60 transition ${
                pathname?.startsWith("/beneficiary") ? "bg-[#002244] text-[#FBBF24]" : "hover:bg-[#004080]"
              }`}
            >
              {t("navBeneficiary")}
            </Link>
          )}
          {user && user.role !== "BENEFICIARY" && (
            <>
              <Link
                href="/official"
                className={`px-4 py-2.5 font-medium border-r border-blue-900/60 transition ${
                  pathname?.startsWith("/official") ? "bg-[#002244] text-[#FBBF24]" : "hover:bg-[#004080]"
                }`}
              >
                {t("navDashboard")}
              </Link>
              <Link
                href="/annotations"
                className={`px-4 py-2.5 font-medium border-r border-blue-900/60 transition ${
                  pathname?.startsWith("/annotations") ? "bg-[#002244] text-[#FBBF24]" : "hover:bg-[#004080]"
                }`}
              >
                {t("navAnnotations")}
              </Link>
            </>
          )}
        </div>
      </nav>
      <GovNoticeStrip />
    </header>
  );
}
