"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { LogOut, Bell, CheckCheck } from "lucide-react";
import { GovMasthead, GovNoticeStrip, GovUtilityStrip } from "./GovShell";
import { useLanguage } from "@/lib/i18n";

interface NotificationItem {
  notification_id: string;
  title: string;
  message: string;
  severity: string;
  action_url?: string | null;
  is_read: boolean;
  created_at: string;
}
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
  const [unreadCount, setUnreadCount] = useState(0);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);

  async function refreshUnread() {
    if (!user) return;
    try {
      const res = await fetch("/api/loantrack/v1/notifications/unread-count");
      if (res.ok) {
        const result = await res.json();
        setUnreadCount(Number(result?.unread_count || 0));
      }
    } catch {
      // Ignore transient network errors.
    }
  }

  async function loadNotifications() {
    if (!user) return;
    try {
      const res = await fetch("/api/loantrack/v1/notifications?limit=10");
      if (res.ok) {
        const result = await res.json();
        setNotifications(Array.isArray(result?.items) ? result.items : []);
        setUnreadCount(Number(result?.unread_count || 0));
      }
    } catch {
      // Ignore transient network errors.
    }
  }

  useEffect(() => {
    if (!user) {
      setUnreadCount(0);
      setNotifications([]);
      return;
    }
    refreshUnread();
    const timer = setInterval(refreshUnread, 30000);
    return () => clearInterval(timer);
  }, [user?.userId]);

  async function toggleNotifications() {
    const next = !notificationsOpen;
    setNotificationsOpen(next);
    if (next) await loadNotifications();
  }

  async function markOneRead(notificationId: string) {
    const res = await fetch(
      `/api/loantrack/v1/notifications/${encodeURIComponent(notificationId)}/read`,
      {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ is_read: true }),
      }
    );
    if (res.ok) await loadNotifications();
  }

  async function markAllRead() {
    const res = await fetch("/api/loantrack/v1/notifications/read-all", {
      method: "POST",
    });
    if (res.ok) await loadNotifications();
  }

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
                  ID: {user.userId} • {t("roleLabel")}:{" "}
                  <span className="font-semibold text-[#7F1D1D]">{user.role}</span>
                </div>
              </div>
              <div className="relative">
                <button
                  type="button"
                  onClick={toggleNotifications}
                  aria-label="Notifications"
                  aria-expanded={notificationsOpen}
                  className="relative inline-flex items-center justify-center p-2 rounded border border-slate-300 text-[#003366] hover:bg-slate-100 focus:outline-none focus:ring-2 focus:ring-[#003366]"
                >
                  <Bell className="w-4 h-4" aria-hidden="true" />
                  {unreadCount > 0 && (
                    <span className="absolute -top-1 -right-1 min-w-4 px-1 rounded-full bg-[#7F1D1D] text-white text-[10px] font-bold text-center">
                      {unreadCount}
                    </span>
                  )}
                </button>

                {notificationsOpen && (
                  <div className="absolute right-0 top-10 w-80 sm:w-96 bg-white text-slate-900 border border-slate-200 rounded shadow-lg z-50 overflow-hidden">
                    <div className="px-3.5 py-2.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
                      <span className="text-xs font-semibold">
                        Notifications ({unreadCount} unread)
                      </span>
                      {unreadCount > 0 && (
                        <button
                          type="button"
                          onClick={markAllRead}
                          className="inline-flex items-center gap-1 text-[11px] font-medium text-[#003366] hover:underline"
                        >
                          <CheckCheck className="w-3.5 h-3.5" aria-hidden="true" />
                          Mark all read
                        </button>
                      )}
                    </div>
                    <div className="max-h-72 overflow-y-auto divide-y divide-slate-100">
                      {notifications.length === 0 ? (
                        <div className="p-4 text-xs text-slate-500 text-center">
                          No notifications yet.
                        </div>
                      ) : (
                        notifications.map((notification) => (
                          <div
                            key={notification.notification_id}
                            className={`p-3 text-xs space-y-1 ${
                              notification.is_read ? "bg-white" : "bg-blue-50/50"
                            }`}
                          >
                            <div className="flex items-start justify-between gap-2">
                              <span className="font-semibold text-slate-900">
                                {notification.title}
                              </span>
                              {!notification.is_read && (
                                <button
                                  type="button"
                                  onClick={() => markOneRead(notification.notification_id)}
                                  className="text-[11px] text-[#003366] hover:underline shrink-0"
                                >
                                  Mark read
                                </button>
                              )}
                            </div>
                            <p className="text-slate-600">{notification.message}</p>
                            <div className="flex items-center justify-between text-[11px] text-slate-400">
                              <span>{new Date(notification.created_at).toLocaleString()}</span>
                              {notification.action_url && (
                                <Link
                                  href={notification.action_url}
                                  onClick={() => setNotificationsOpen(false)}
                                  className="text-[#003366] font-medium hover:underline"
                                >
                                  Open
                                </Link>
                              )}
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                )}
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
      <nav aria-label="Primary navigation" className="bg-[#003366] text-white border-b-2 border-[#b45309]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-wrap items-center gap-1 text-xs sm:text-sm">
          <Link
            href="/"
            className={`px-4 py-2.5 font-medium border-r border-blue-900/60 transition ${
              pathname === "/" ? "bg-[#002244] text-amber-300" : "hover:bg-[#004080]"
            }`}
          >
            {t("navHome")}
          </Link>
          {user && user.role === "BENEFICIARY" && (
            <Link
              href="/beneficiary"
              className={`px-4 py-2.5 font-medium border-r border-blue-900/60 transition ${
                pathname?.startsWith("/beneficiary") ? "bg-[#002244] text-amber-300" : "hover:bg-[#004080]"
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
                  pathname?.startsWith("/official") ? "bg-[#002244] text-amber-300" : "hover:bg-[#004080]"
                }`}
              >
                {t("navDashboard")}
              </Link>
              <Link
                href="/annotations"
                className={`px-4 py-2.5 font-medium border-r border-blue-900/60 transition ${
                  pathname?.startsWith("/annotations") ? "bg-[#002244] text-amber-300" : "hover:bg-[#004080]"
                }`}
              >
                {t("navAnnotations")}
              </Link>
            </>
          )}
        </div>
      </nav>
      <GovNoticeStrip />
      {user && (
        <div className="bg-slate-200/80 border-b border-slate-300 text-xs text-slate-700">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-1.5 flex items-center gap-2">
            <Link href="/" className="text-[#003366] font-medium hover:underline">
              {t("navHome")}
            </Link>
            <span aria-hidden="true">/</span>
            <span className="font-semibold text-slate-900">
              {pathname?.startsWith("/beneficiary")
                ? t("navBeneficiary")
                : pathname?.startsWith("/annotations")
                  ? t("navAnnotations")
                  : t("navDashboard")}
            </span>
          </div>
        </div>
      )}
    </header>
  );
}
