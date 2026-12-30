"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BarChart3,
  Bell,
  Building2,
  CalendarDays,
  Check,
  ChevronDown,
  Coffee,
  CreditCard,
  DoorOpen,
  Headphones,
  LayoutDashboard,
  LogOut,
  Maximize2,
  Monitor,
  Moon,
  PanelLeft,
  Plus,
  Search,
  Settings,
  Sun,
  Tv,
  UserCircle,
  Users,
} from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { LanguageSwitcher } from "@/components/language-switcher";
import { Modal, Tooltip, useDismissPopover } from "@/components/ui";
import { apiFetch, getStoredBranch } from "@/lib/api";
import { tr } from "@/lib/i18n";

interface NavItem {
  href: string;
  label: string;
  module: string;
  icon: React.ComponentType<{ className?: string }>;
  group: string;
}

const NAV_ITEMS: NavItem[] = [
  { href: "/dashboard", label: "Executive Dashboard", module: "dashboard", icon: LayoutDashboard, group: "Overview" },
  { href: "/bookings", label: "Reservations & BEO", module: "bookings", icon: CalendarDays, group: "Operations" },
  { href: "/pantry", label: "Pantry & Catering", module: "catering", icon: Coffee, group: "Operations" },
  { href: "/support", label: "IT Support & Checklists", module: "support", icon: Headphones, group: "Operations" },
  { href: "/signage", label: "Door & Lobby Signage", module: "signage", icon: Tv, group: "Operations" },
  { href: "/billing", label: "Billing & KHQR", module: "billing", icon: CreditCard, group: "Finance" },
  { href: "/reports", label: "Reports & Journal", module: "reports", icon: BarChart3, group: "Finance" },
  { href: "/ops/rooms", label: "Rooms & Split Halls", module: "rooms", icon: DoorOpen, group: "Directory" },
  { href: "/ops/customers", label: "Customers & Hosts", module: "customers", icon: Users, group: "Directory" },
  { href: "/ops/equipment", label: "AV Equipment", module: "equipment", icon: Monitor, group: "Directory" },
  { href: "/settings", label: "System Settings", module: "admin", icon: Settings, group: "Administration" },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, branches, can, switchBranch, signOut } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const sidebarRef = useRef<HTMLDivElement>(null);

  const [collapsed, setCollapsed] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [quickOpen, setQuickOpen] = useState(false);
  const [branchOpen, setBranchOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [userOpen, setUserOpen] = useState(false);
  const [dark, setDark] = useState(false);
  const [accent, setAccent] = useState("emerald");
  const [fontSize, setFontSize] = useState("md");
  const [notifications, setNotifications] = useState<{ unread_count: number; items: any[] }>({ unread_count: 0, items: [] });

  const quickRef = useRef<HTMLDivElement>(null);
  const branchRef = useRef<HTMLDivElement>(null);
  const notifRef = useRef<HTMLDivElement>(null);
  const userRef = useRef<HTMLDivElement>(null);

  useDismissPopover(quickOpen, () => setQuickOpen(false), quickRef);
  useDismissPopover(branchOpen, () => setBranchOpen(false), branchRef);
  useDismissPopover(notifOpen, () => setNotifOpen(false), notifRef);
  useDismissPopover(userOpen, () => setUserOpen(false), userRef);

  // Preserve sidebar internal scroll position across navigation
  useEffect(() => {
    const saved = sessionStorage.getItem("emrs_admin_sidebar_scroll");
    if (sidebarRef.current && saved) {
      sidebarRef.current.scrollTop = Number(saved);
    }
  }, [pathname]);

  useEffect(() => {
    setDark(document.documentElement.classList.contains("dark"));
    setAccent(document.documentElement.getAttribute("data-accent") || "emerald");
    setFontSize(document.documentElement.getAttribute("data-font") || "md");
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSearchOpen((v) => !v);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    if (!user) return;
    apiFetch<{ unread_count: number; items: any[] }>("/notifications")
      .then(setNotifications)
      .catch(() => {});
  }, [user, pathname]);

  const toggleDark = (isDark: boolean) => {
    setDark(isDark);
    document.documentElement.classList.toggle("dark", isDark);
    if (isDark) document.documentElement.setAttribute("data-theme", "dark");
    else document.documentElement.removeAttribute("data-theme");
    localStorage.setItem("emrs_admin_theme", isDark ? "dark" : "light");
  };

  const applyAccent = (a: string) => {
    setAccent(a);
    document.documentElement.setAttribute("data-accent", a);
    localStorage.setItem("emrs_admin_accent", a);
  };

  const applyFont = (f: string) => {
    setFontSize(f);
    document.documentElement.setAttribute("data-font", f);
    localStorage.setItem("emrs_admin_font", f);
  };

  const activeBranchId = user?.role_code === "hq_admin" ? getStoredBranch() : user?.branch_id || "ALL";
  const activeBranch = branches.find((b) => b.id === activeBranchId);
  const effectiveRate = activeBranch?.exchange_rate_override || 4100;

  const visibleNav = NAV_ITEMS.filter((item) => item.module === "admin" ? (can("admin", "view") || can("iam", "view")) : can(item.module, "view"));
  const groups = Array.from(new Set(visibleNav.map((i) => i.group)));

  const initials = (user?.full_name || "EM")
    .split(" ")
    .slice(0, 2)
    .map((s) => s[0])
    .join("")
    .toUpperCase();

  return (
    <div className="min-h-screen flex bg-bg text-text">
      {/* Sticky 100vh Collapsible Sidebar (GMS Surface) */}
      <aside
        className={`sticky top-0 h-screen shrink-0 border-r border-border bg-sidebar flex flex-col transition-all duration-200 ${
          collapsed ? "w-[72px]" : "w-64"
        }`}
      >
        <div className="h-14 px-3.5 border-b border-border flex items-center gap-2.5 shrink-0">
          <div className="relative w-8 h-8 rounded-xl bg-primary text-primary-fg flex items-center justify-center font-bold text-xs shrink-0 shadow-xs">
            MP
            <span className="absolute -right-0.5 -bottom-0.5 w-2.5 h-2.5 rounded-full border-2 border-sidebar bg-gold" />
          </div>
          {!collapsed && (
            <div className="min-w-0">
              <div className="text-xs font-bold text-text truncate">Mekong Pavilion</div>
              <div className="text-[10px] text-text-muted truncate khmer-safe">{tr("Venue & Hall Console")}</div>
            </div>
          )}
        </div>

        <nav
          ref={sidebarRef}
          onScroll={(e) => sessionStorage.setItem("emrs_admin_sidebar_scroll", String(e.currentTarget.scrollTop))}
          className="flex-1 overflow-y-auto px-2.5 py-3 space-y-4"
        >
          {groups.map((grp) => (
            <div key={grp}>
              {!collapsed && (
                <div className="px-2.5 mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-text-muted khmer-safe">
                  {tr(grp)}
                </div>
              )}
              <div className="space-y-0.5">
                {visibleNav
                  .filter((i) => i.group === grp)
                  .map((item) => {
                    const Icon = item.icon;
                    const active = pathname === item.href || pathname?.endsWith(item.href);
                    const linkEl = (
                      <Link
                        key={item.href}
                        href={item.href}
                        className={`flex items-center gap-2.5 px-2.5 py-2 rounded-xl text-xs font-medium transition-colors khmer-safe ${
                          active
                            ? "bg-accent text-primary"
                            : "text-text-muted hover:bg-card-muted hover:text-text"
                        }`}
                      >
                        <Icon className="w-4 h-4 shrink-0" />
                        {!collapsed && <span className="truncate">{tr(item.label)}</span>}
                      </Link>
                    );
                    return collapsed ? (
                      <Tooltip key={item.href} content={item.label}>
                        {linkEl}
                      </Tooltip>
                    ) : (
                      linkEl
                    );
                  })}
              </div>
            </div>
          ))}
        </nav>

        {/* Bottom-of-Sidebar Identity & Role Card */}
        <div className="p-2.5 border-t border-border shrink-0">
          <Link
            href="/account"
            className="flex items-center gap-2.5 p-2 rounded-xl bg-card-muted/60 hover:bg-card-muted transition-colors"
          >
            <div className="w-8 h-8 rounded-lg bg-primary text-primary-fg flex items-center justify-center text-xs font-bold shrink-0">
              {initials}
            </div>
            {!collapsed && (
              <div className="min-w-0 flex-1">
                <div className="text-xs font-semibold text-text truncate">{user?.full_name || "Staff"}</div>
                <div className="text-[10px] text-text-muted truncate capitalize">
                  {(user?.role_code || "").replace("_", " ")} • {activeBranch ? activeBranch.code : tr("All Branches")}
                </div>
              </div>
            )}
          </Link>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Single-Line Top Bar */}
        <header className="sticky top-0 z-30 h-14 px-4 border-b border-border bg-card/90 backdrop-blur-md flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 min-w-0">
            <Tooltip content="Toggle sidebar">
              <button
                type="button"
                onClick={() => setCollapsed((v) => !v)}
                className="h-9 w-9 rounded-lg border border-border bg-card hover:bg-card-muted flex items-center justify-center text-text-muted hover:text-text shrink-0 cursor-pointer"
                aria-label="Toggle sidebar"
              >
                <PanelLeft className="w-4 h-4" />
              </button>
            </Tooltip>

            <button
              type="button"
              onClick={() => setSearchOpen(true)}
              className="h-9 px-3 rounded-lg border border-border bg-card-muted/50 hover:bg-card-muted flex items-center gap-2 text-xs text-text-muted whitespace-nowrap shrink-0 cursor-pointer"
            >
              <Search className="w-3.5 h-3.5" />
              <span className="hidden lg:inline khmer-safe">{tr("Quick search...")}</span>
              <kbd className="px-1.5 py-0.5 rounded bg-card border border-border text-[10px] font-mono">Ctrl+K</kbd>
            </button>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            {/* Quick Create (+) */}
            <div ref={quickRef} className="relative shrink-0">
              <Tooltip content="Quick create">
                <button
                  type="button"
                  onClick={() => setQuickOpen((v) => !v)}
                  className="h-9 w-9 rounded-lg bg-primary text-primary-fg hover:opacity-90 flex items-center justify-center shrink-0 cursor-pointer"
                >
                  <Plus className="w-4 h-4" />
                </button>
              </Tooltip>
              {quickOpen && (
                <div className="absolute right-0 mt-1.5 w-48 rounded-xl border border-border bg-card shadow-xl py-1 z-[130]">
                  <button
                    type="button"
                    onClick={() => { setQuickOpen(false); router.push("/bookings?new=1"); }}
                    className="w-full px-3 py-2 text-left text-xs hover:bg-card-muted text-text khmer-safe cursor-pointer"
                  >
                    {tr("New Reservation")}
                  </button>
                  <button
                    type="button"
                    onClick={() => { setQuickOpen(false); router.push("/pantry"); }}
                    className="w-full px-3 py-2 text-left text-xs hover:bg-card-muted text-text khmer-safe cursor-pointer"
                  >
                    {tr("Pantry Queue")}
                  </button>
                  <button
                    type="button"
                    onClick={() => { setQuickOpen(false); router.push("/support"); }}
                    className="w-full px-3 py-2 text-left text-xs hover:bg-card-muted text-text khmer-safe cursor-pointer"
                  >
                    {tr("Log IT Support Ticket")}
                  </button>
                </div>
              )}
            </div>

            {/* Branch Switcher Pill */}
            <div ref={branchRef} className="relative shrink-0">
              <button
                type="button"
                onClick={() => user?.role_code === "hq_admin" && setBranchOpen((v) => !v)}
                className="h-9 px-3 rounded-full border border-border bg-card hover:bg-card-muted flex items-center gap-1.5 text-xs font-medium text-text whitespace-nowrap shrink-0 cursor-pointer"
                aria-haspopup="listbox"
              >
                <Building2 className="w-3.5 h-3.5 text-primary shrink-0" />
                <span className="px-1.5 py-0.5 rounded bg-accent text-primary text-[10px] font-bold">
                  {activeBranch ? activeBranch.code : "ALL"}
                </span>
                <span className="hidden md:inline max-w-[140px] truncate khmer-safe">
                  {activeBranch ? activeBranch.name_en : tr("All Branches")}
                </span>
                {user?.role_code === "hq_admin" && <ChevronDown className="w-3.5 h-3.5 text-text-muted" />}
              </button>
              {branchOpen && user?.role_code === "hq_admin" && (
                <div role="listbox" className="absolute right-0 mt-1.5 w-64 rounded-xl border border-border bg-card shadow-xl py-1 z-[130]">
                  <button
                    type="button"
                    onClick={() => { setBranchOpen(false); switchBranch("ALL"); }}
                    className="w-full px-3 py-2 text-left text-xs hover:bg-card-muted flex items-center justify-between text-text khmer-safe cursor-pointer"
                  >
                    <span>{tr("All Branches")}</span>
                    {activeBranchId === "ALL" && <Check className="w-3.5 h-3.5 text-primary" />}
                  </button>
                  {branches.map((b) => (
                    <button
                      key={b.id}
                      type="button"
                      onClick={() => { setBranchOpen(false); switchBranch(b.id); }}
                      className="w-full px-3 py-2 text-left text-xs hover:bg-card-muted flex items-center justify-between gap-2 text-text cursor-pointer"
                    >
                      <div className="min-w-0">
                        <div className="font-medium truncate">{b.name_en}</div>
                        <div className="text-[10px] text-text-muted truncate khmer-safe">{b.code} • {b.name_kh}</div>
                      </div>
                      {activeBranchId === b.id && <Check className="w-3.5 h-3.5 text-primary shrink-0" />}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {/* Exchange Rate Pill */}
            <div className="hidden xl:flex h-9 px-2.5 rounded-lg border border-border bg-card-muted/50 items-center text-[11px] font-medium text-text-muted tabular-nums whitespace-nowrap shrink-0">
              $1 = {effectiveRate.toLocaleString()} ៛
            </div>

            <LanguageSwitcher />

            {/* Notifications Dropdown */}
            <div ref={notifRef} className="relative shrink-0">
              <button
                type="button"
                onClick={() => setNotifOpen((v) => !v)}
                className="relative h-9 w-9 rounded-lg border border-border bg-card hover:bg-card-muted flex items-center justify-center text-text-muted hover:text-text cursor-pointer"
              >
                <Bell className="w-4 h-4" />
                {notifications.unread_count > 0 && (
                  <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-danger text-white text-[10px] font-bold flex items-center justify-center">
                    {notifications.unread_count}
                  </span>
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-1.5 w-80 rounded-xl border border-border bg-card shadow-xl overflow-hidden z-[130]">
                  <div className="px-3 py-2 border-b border-border flex items-center justify-between">
                    <span className="text-xs font-semibold text-text khmer-safe">{tr("Notifications")}</span>
                    <button
                      type="button"
                      onClick={async () => {
                        await apiFetch("/notifications/read-all", { method: "POST" });
                        setNotifications((n) => ({ ...n, unread_count: 0, items: n.items.map((x) => ({ ...x, is_read: true })) }));
                      }}
                      className="text-[11px] text-primary hover:underline cursor-pointer"
                    >
                      {tr("Mark all read")}
                    </button>
                  </div>
                  <div className="max-h-72 overflow-y-auto divide-y divide-border">
                    {notifications.items.slice(0, 8).map((n) => (
                      <button
                        key={n.id}
                        type="button"
                        onClick={() => { setNotifOpen(false); router.push(n.link_url || "/dashboard"); }}
                        className="w-full px-3 py-2.5 text-left hover:bg-card-muted cursor-pointer"
                      >
                        <div className="text-xs font-medium text-text">{n.title}</div>
                        <div className="text-[11px] text-text-muted line-clamp-2">{n.message}</div>
                      </button>
                    ))}
                    {notifications.items.length === 0 && (
                      <div className="px-3 py-6 text-center text-xs text-text-muted">{tr("All caught up")}</div>
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* User Menu */}
            <div ref={userRef} className="relative shrink-0">
              <button
                type="button"
                onClick={() => setUserOpen((v) => !v)}
                className="h-9 px-2 rounded-lg border border-border bg-card hover:bg-card-muted flex items-center gap-1.5 cursor-pointer"
              >
                <span className="w-6 h-6 rounded-md bg-primary text-primary-fg text-[11px] font-bold flex items-center justify-center">
                  {initials}
                </span>
                <ChevronDown className="w-3.5 h-3.5 text-text-muted" />
              </button>
              {userOpen && (
                <div className="absolute right-0 mt-1.5 w-60 rounded-xl border border-border bg-card shadow-xl p-2 space-y-2 z-[130]">
                  <div className="px-2 py-1 border-b border-border">
                    <div className="text-xs font-semibold text-text truncate">{user?.full_name}</div>
                    <div className="text-[11px] text-text-muted truncate">{user?.email}</div>
                  </div>
                  <div className="px-2 flex items-center justify-between">
                    <span className="text-[11px] text-text-muted">{tr("Theme")}</span>
                    <div className="flex gap-1">
                      <button type="button" onClick={() => toggleDark(false)} className={`p-1.5 rounded-md cursor-pointer ${!dark ? "bg-accent text-primary" : "text-text-muted"}`}><Sun className="w-3.5 h-3.5" /></button>
                      <button type="button" onClick={() => toggleDark(true)} className={`p-1.5 rounded-md cursor-pointer ${dark ? "bg-accent text-primary" : "text-text-muted"}`}><Moon className="w-3.5 h-3.5" /></button>
                    </div>
                  </div>
                  <div className="px-2 flex items-center justify-between">
                    <span className="text-[11px] text-text-muted">{tr("Accent")}</span>
                    <div className="flex gap-1.5">
                      {(
                        [
                          ["emerald", "oklch(0.47 0.095 168)"],
                          ["blue", "oklch(0.5 0.16 255)"],
                          ["violet", "oklch(0.5 0.18 295)"],
                          ["amber", "oklch(0.55 0.13 60)"],
                          ["rose", "oklch(0.52 0.17 12)"],
                          ["slate", "oklch(0.42 0.04 255)"],
                        ] as const
                      ).map(([c, bg]) => (
                        <button
                          key={c}
                          type="button"
                          onClick={() => applyAccent(c)}
                          className={`w-4 h-4 rounded-full cursor-pointer ${accent === c ? "ring-2 ring-offset-1 ring-text" : ""}`}
                          style={{ background: bg }}
                        />
                      ))}
                    </div>
                  </div>
                  <div className="px-2 flex items-center justify-between">
                    <span className="text-[11px] text-text-muted">{tr("Text Size")}</span>
                    <div className="flex gap-1">
                      {(["sm", "md", "lg", "xl"] as const).map((sz) => (
                        <button
                          key={sz}
                          type="button"
                          onClick={() => applyFont(sz)}
                          className={`px-1.5 py-0.5 rounded text-[10px] uppercase cursor-pointer ${fontSize === sz ? "bg-accent text-primary font-bold" : "text-text-muted"}`}
                        >
                          {sz}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="pt-1 border-t border-border space-y-0.5">
                    <button
                      type="button"
                      onClick={() => {
                        if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
                        else document.exitFullscreen?.();
                      }}
                      className="w-full px-2 py-1.5 rounded-lg text-left text-xs hover:bg-card-muted flex items-center gap-2 text-text cursor-pointer"
                    >
                      <Maximize2 className="w-3.5 h-3.5 text-text-muted" />
                      {tr("Toggle Fullscreen")}
                    </button>
                    <Link
                      href="/account"
                      onClick={() => setUserOpen(false)}
                      className="w-full px-2 py-1.5 rounded-lg text-left text-xs hover:bg-card-muted flex items-center gap-2 text-text"
                    >
                      <UserCircle className="w-3.5 h-3.5 text-text-muted" />
                      {tr("My Account")}
                    </Link>
                    <button
                      type="button"
                      onClick={() => { setUserOpen(false); signOut(); }}
                      className="w-full px-2 py-1.5 rounded-lg text-left text-xs hover:bg-danger-soft text-danger flex items-center gap-2 cursor-pointer"
                    >
                      <LogOut className="w-3.5 h-3.5" />
                      {tr("Sign Out")}
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="flex-1 p-5 max-w-[1600px] w-full mx-auto">{children}</main>
      </div>

      {/* Ctrl+K Global Search Modal */}
      <Modal open={searchOpen} onClose={() => setSearchOpen(false)} title="Quick Navigation">
        <input
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder={tr("Jump to workspace...")}
          autoFocus
          className="w-full h-10 px-3 rounded-xl border border-border bg-card-muted/50 text-xs text-text focus:outline-none mb-3"
        />
        <div className="space-y-1">
          {visibleNav
            .filter((i) => tr(i.label).toLowerCase().includes(searchQuery.toLowerCase()))
            .map((i) => {
              const Icon = i.icon;
              return (
                <button
                  key={i.href}
                  type="button"
                  onClick={() => { setSearchOpen(false); router.push(i.href); }}
                  className="w-full px-3 py-2 rounded-xl hover:bg-card-muted flex items-center gap-2.5 text-xs text-text cursor-pointer"
                >
                  <Icon className="w-4 h-4 text-primary" />
                  <span>{tr(i.label)}</span>
                </button>
              );
            })}
        </div>
      </Modal>
    </div>
  );
}
