"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Building2, CalendarCheck, Coffee, DoorOpen, QrCode, Tv, Users } from "lucide-react";
import { PublicShell } from "@/components/public-shell";
import { formatKhr, formatUsd, publicFetch } from "@/lib/api";
import { tr } from "@/lib/i18n";

export default function StorefrontPage() {
  const [data, setData] = useState<any>(null);
  const [selectedBranch, setSelectedBranch] = useState("ALL");

  useEffect(() => {
    publicFetch("/public/storefront").then(setData).catch(() => {});
  }, []);

  const branches = data?.branches || [];
  const rooms = (data?.rooms || []).filter((r: any) => selectedBranch === "ALL" || r.branch_id === selectedBranch);
  const packages = data?.catering_packages || [];
  const exRate = data?.global_exchange_rate_khr || 4100;

  return (
    <PublicShell contact={data?.contact}>
      {/* GMS Deep-Emerald & Gold Hero Section */}
      <section className="relative overflow-hidden bg-[linear-gradient(150deg,oklch(0.3_0.06_175),oklch(0.22_0.045_195))] text-white py-14 px-4">
        <div aria-hidden className="absolute -top-24 -left-24 size-96 rounded-full bg-[oklch(0.6_0.12_165)] opacity-25 blur-3xl" />
        <div aria-hidden className="absolute -right-20 bottom-0 size-80 rounded-full bg-[oklch(0.75_0.13_80)] opacity-20 blur-3xl" />
        <div aria-hidden className="absolute inset-0 bg-[radial-gradient(circle_at_1px_1px,rgb(255_255_255/0.06)_1px,transparent_0)] [background-size:22px_22px]" />
        <div className="relative max-w-6xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 space-y-4">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 ring-1 ring-white/15 text-xs font-medium">
              <Building2 className="w-3.5 h-3.5 text-[oklch(0.82_0.13_80)]" />
              <span>{branches.length} {tr("Branches Across Cambodia")} • USD & KHR • Bakong KHQR</span>
            </div>
            <h1 className="text-3xl sm:text-4xl font-bold tracking-tight khmer-safe">
              {tr("Book Meeting Rooms, Split Halls & Catering in Seconds")}
            </h1>
            <p className="text-sm text-white/75 max-w-xl khmer-safe">
              {tr("Real-time split-hall availability, instant Bakong KHQR deposits, curated Khmer coffee breaks and in-room Table QR guest concierge.")}
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link
                href="/book"
                className="h-10 px-5 rounded-xl bg-[oklch(0.75_0.13_80)] hover:opacity-95 text-[oklch(0.22_0.05_70)] text-xs font-bold flex items-center gap-2 shadow-sm"
              >
                <CalendarCheck className="w-4 h-4" />
                {tr("Reserve a Room or Hall")}
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                href="/room/qr-pp-hall-a-2026"
                className="h-10 px-4 rounded-xl bg-white/10 ring-1 ring-white/20 hover:bg-white/15 text-white text-xs font-medium flex items-center gap-2"
              >
                <QrCode className="w-4 h-4" />
                {tr("Try In-Room Table QR Hub")}
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5 grid grid-cols-2 gap-3">
            {branches.map((b: any) => (
              <div key={b.id} className="p-4 rounded-2xl bg-white/10 border border-white/15 backdrop-blur-xs space-y-2">
                <div className="text-[11px] font-mono text-[oklch(0.84_0.12_80)]">{b.code}</div>
                <div className="text-sm font-semibold">{b.name_en}</div>
                <div className="text-xs text-white/70 khmer-safe">{b.name_kh}</div>
                <div className="text-[11px] text-white/70 tabular-nums">{b.open_time} – {b.close_time}</div>
                <Link
                  href={`/display/lobby/${b.id}`}
                  className="inline-flex items-center gap-1 text-[11px] text-[oklch(0.84_0.12_80)] hover:underline pt-1"
                >
                  <Tv className="w-3 h-3" /> {tr("Lobby TV Board")}
                </Link>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Live Spaces Directory */}
      <section className="max-w-6xl mx-auto px-4 py-10 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold text-text khmer-safe">{tr("Featured Meeting Rooms & Split Halls")}</h2>
            <p className="text-xs text-text-muted khmer-safe">{tr("Live inventory synced directly from venue operations")}</p>
          </div>
          <div className="flex flex-wrap gap-1.5">
            <button
              type="button"
              onClick={() => setSelectedBranch("ALL")}
              className={`px-3 py-1.5 rounded-full text-xs font-medium border cursor-pointer ${
                selectedBranch === "ALL" ? "border-primary bg-accent text-primary" : "border-border bg-card text-text-muted"
              }`}
            >
              {tr("All Branches")}
            </button>
            {branches.map((b: any) => (
              <button
                key={b.id}
                type="button"
                onClick={() => setSelectedBranch(b.id)}
                className={`px-3 py-1.5 rounded-full text-xs font-medium border cursor-pointer ${
                  selectedBranch === b.id ? "border-primary bg-accent text-primary" : "border-border bg-card text-text-muted"
                }`}
              >
                {b.name_en}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {rooms.map((rm: any) => (
            <div key={rm.id} className="rounded-2xl border border-border bg-card p-5 flex flex-col justify-between gap-4 shadow-xs hover:border-primary/40 transition-colors">
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[11px] font-mono text-primary font-semibold">{rm.code}</span>
                  <span className="px-2 py-0.5 rounded-full bg-card-muted text-[11px] text-text-muted">
                    {rm.floor} • <Users className="w-3 h-3 inline mr-0.5" />{rm.capacity}
                  </span>
                </div>
                <div>
                  <h3 className="text-sm font-bold text-text">{rm.name_en}</h3>
                  <div className="text-xs text-text-muted khmer-safe">{rm.name_kh}</div>
                </div>
                <p className="text-xs text-text-muted line-clamp-2">{rm.description_en}</p>
                <div className="flex flex-wrap gap-1 pt-1">
                  {(rm.amenities || []).slice(0, 4).map((am: string) => (
                    <span key={am} className="px-2 py-0.5 rounded-md bg-card-muted text-[10px] text-text-muted">
                      {am}
                    </span>
                  ))}
                </div>
              </div>

              <div className="pt-3 border-t border-border space-y-3">
                <div className="flex items-baseline justify-between">
                  <div>
                    <span className="text-base font-bold text-text tabular-nums">{formatUsd(rm.half_day_rate_usd)}</span>
                    <span className="text-[11px] text-text-muted"> / {tr("Half Day")}</span>
                  </div>
                  <span className="text-[11px] text-text-muted tabular-nums">
                    {formatKhr(rm.half_day_rate_usd * exRate)}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <Link
                    href={`/book?room=${rm.id}&branch=${rm.branch_id}`}
                    className="flex-1 h-9 rounded-xl bg-primary text-primary-fg text-xs font-semibold flex items-center justify-center"
                  >
                    {tr("Book Now")}
                  </Link>
                  <Link
                    href={`/display/room/${rm.id}`}
                    className="h-9 px-2.5 rounded-xl border border-border bg-card hover:bg-card-muted text-[11px] text-text-muted flex items-center gap-1"
                  >
                    <DoorOpen className="w-3.5 h-3.5" />
                    {tr("Door")}
                  </Link>
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Catering Packages */}
        {packages.length > 0 && (
          <div className="pt-6 space-y-4">
            <h2 className="text-lg font-bold text-text flex items-center gap-2 khmer-safe">
              <Coffee className="w-5 h-5 text-primary" />
              {tr("Curated Coffee Break & Catering Packages")}
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {packages.map((p: any) => (
                <div key={p.id} className="rounded-2xl border border-border bg-card p-4 flex items-center justify-between gap-4">
                  <div>
                    <div className="text-sm font-semibold text-text">{p.name_en}</div>
                    <div className="text-xs text-primary khmer-safe">{p.name_kh}</div>
                    <div className="text-xs text-text-muted mt-1">{p.description_en}</div>
                  </div>
                  <div className="text-right shrink-0">
                    <div className="text-base font-bold text-text tabular-nums">{formatUsd(p.price_per_person_usd)}</div>
                    <div className="text-[11px] text-text-muted">{tr("per person")}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </section>
    </PublicShell>
  );
}
