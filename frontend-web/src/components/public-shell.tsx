"use client";

import React from "react";
import Link from "next/link";
import { Building2, CalendarCheck, QrCode } from "lucide-react";
import { LanguageSwitcher } from "@/components/language-switcher";
import { tr } from "@/lib/i18n";

export function PublicShell({
  contact,
  children,
}: {
  contact?: { phone?: string; email?: string; address_en?: string };
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-screen flex flex-col bg-bg text-text">
      <header className="sticky top-0 z-40 h-15 border-b border-border bg-card/90 backdrop-blur-md">
        <div className="max-w-6xl mx-auto h-full px-4 flex items-center justify-between gap-3">
          <Link href="/" className="flex items-center gap-2.5 whitespace-nowrap shrink-0">
            <div className="relative w-8 h-8 rounded-xl bg-primary text-primary-fg flex items-center justify-center shadow-xs">
              <Building2 className="w-4 h-4" />
              <span className="absolute -right-0.5 -bottom-0.5 w-2.5 h-2.5 rounded-full border-2 border-card bg-gold" />
            </div>
            <div>
              <div className="text-sm font-bold text-text leading-tight">Mekong Pavilion Venues</div>
              <div className="text-[10px] text-text-muted khmer-safe">{tr("Event, Meeting Room & Hall Booking")}</div>
            </div>
          </Link>

          <nav className="flex items-center gap-2 shrink-0">
            <Link
              href="/book"
              className="h-9 px-3.5 rounded-xl bg-primary text-primary-fg text-xs font-semibold flex items-center gap-1.5 whitespace-nowrap shrink-0"
            >
              <CalendarCheck className="w-3.5 h-3.5" />
              {tr("Book a Venue")}
            </Link>
            <Link
              href="/room/qr-pp-hall-a-2026"
              className="hidden sm:flex h-9 px-3 rounded-xl border border-border bg-card hover:bg-card-muted text-xs font-medium text-text items-center gap-1.5 whitespace-nowrap shrink-0"
            >
              <QrCode className="w-3.5 h-3.5 text-primary" />
              {tr("Table QR Hub")}
            </Link>
            <LanguageSwitcher />
          </nav>
        </div>
      </header>

      <main className="flex-1">{children}</main>

      <footer className="border-t border-border bg-card mt-12">
        <div className="max-w-6xl mx-auto px-4 py-6 flex flex-wrap items-center justify-between gap-3 text-xs text-text-muted">
          <div>
            <div className="font-semibold text-text">Mekong Pavilion Venues</div>
            <div className="mt-0.5">{contact?.address_en || "Phnom Penh & Siem Reap, Kingdom of Cambodia"}</div>
          </div>
          <div className="flex flex-wrap gap-4 tabular-nums">
            <span>{contact?.phone || "+855 23 998 410"}</span>
            <span>{contact?.email || "events@mekongpavilion.com.kh"}</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
