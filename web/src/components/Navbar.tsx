"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ShieldCheck, LogOut, Bell, CheckCheck } from "lucide-react";

interface NavbarProps {
  user: {
    userId: string;
    displayName: string;
    role: string;
  } | null;
}

interface NotificationItem {
  notification_id: string;
  title: string;
  message: string;
  severity: string;
  action_url?: string | null;
  is_read: boolean;
  created_at: string;
}

export function Navbar({ user }: NavbarProps) {
  const router = useRouter();
  const [unreadCount, setUnreadCount] = useState(0);
  const [open, setOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);

  async function refreshUnread() {
    if (!user) return;
    try {
      const res = await fetch("/api/loantrack/v1/notifications/unread-count");
      if (res.ok) {
        const data = await res.json();
        setUnreadCount(Number(data?.unread_count || 0));
      }
    } catch {
      // Ignore transient network errors in header polling
    }
  }

  async function loadNotifications() {
    if (!user) return;
    try {
      const res = await fetch("/api/loantrack/v1/notifications?limit=10");
      if (res.ok) {
        const data = await res.json();
        setNotifications(Array.isArray(data?.items) ? data.items : []);
        setUnreadCount(Number(data?.unread_count || 0));
      }
    } catch {
      // Ignore transient network errors
    }
  }

  useEffect(() => {
    if (!user) return;
    refreshUnread();
    const timer = setInterval(refreshUnread, 30000);
    return () => clearInterval(timer);
  }, [user?.userId]);

  async function toggleBell() {
    const next = !open;
    setOpen(next);
    if (next) {
      await loadNotifications();
    }
  }

  async function markOneRead(id: string) {
    const res = await fetch(`/api/loantrack/v1/notifications/${id}/read`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ is_read: true }),
    });
    if (res.ok) {
      await loadNotifications();
    }
  }

  async function markAllRead() {
    const res = await fetch("/api/loantrack/v1/notifications/read-all", { method: "POST" });
    if (res.ok) {
      await loadNotifications();
    }
  }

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
          <div className="flex items-center gap-3 text-xs sm:text-sm relative">
            <button
              type="button"
              onClick={toggleBell}
              aria-label="Notifications"
              className="relative inline-flex items-center justify-center p-2 rounded bg-slate-800 hover:bg-slate-700 text-slate-100 border border-slate-600 focus:outline-none focus:ring-2 focus:ring-teal-400"
            >
              <Bell className="w-4 h-4" aria-hidden="true" />
              {unreadCount > 0 && (
                <span className="ml-1 px-1.5 py-0.2 rounded-full bg-teal-500 text-[10px] font-bold text-slate-950">
                  {unreadCount}
                </span>
              )}
            </button>

            {open && (
              <div className="absolute right-0 top-12 w-80 sm:w-96 bg-white text-slate-900 border border-slate-200 rounded-lg shadow-lg z-50 overflow-hidden">
                <div className="px-3.5 py-2.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-900">Notifications ({unreadCount} unread)</span>
                  {unreadCount > 0 && (
                    <button
                      type="button"
                      onClick={markAllRead}
                      className="inline-flex items-center gap-1 text-[11px] font-medium text-teal-700 hover:text-teal-900"
                    >
                      <CheckCheck className="w-3.5 h-3.5" aria-hidden="true" /> Mark all read
                    </button>
                  )}
                </div>
                <div className="max-h-72 overflow-y-auto divide-y divide-slate-100">
                  {notifications.length === 0 ? (
                    <div className="p-4 text-xs text-slate-500 text-center">No notifications yet.</div>
                  ) : (
                    notifications.map((n) => (
                      <div key={n.notification_id} className={`p-3 text-xs space-y-1 ${n.is_read ? "bg-white" : "bg-teal-50/50"}`}>
                        <div className="flex items-start justify-between gap-2">
                          <span className="font-semibold text-slate-900">{n.title}</span>
                          {!n.is_read && (
                            <button
                              type="button"
                              onClick={() => markOneRead(n.notification_id)}
                              className="text-[11px] text-teal-700 hover:underline shrink-0"
                            >
                              Mark read
                            </button>
                          )}
                        </div>
                        <p className="text-slate-600">{n.message}</p>
                        <div className="flex items-center justify-between text-[11px] text-slate-400">
                          <span>{new Date(n.created_at).toLocaleString()}</span>
                          {n.action_url && (
                            <Link
                              href={n.action_url}
                              onClick={() => setOpen(false)}
                              className="text-teal-700 font-medium hover:underline"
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
