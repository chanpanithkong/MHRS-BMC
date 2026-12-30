"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  AlertTriangle,
  CalendarDays,
  Coffee,
  DollarSign,
  Download,
  Headphones,
  LayoutDashboard,
  Plus,
} from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { useAuth } from "@/components/auth-provider";
import { DonutChart, TrendChart } from "@/components/charts";
import { DashboardSkeleton } from "@/components/skeletons";
import { Badge, PageHeader, Section, StatCard, TableEmpty, Th } from "@/components/ui";
import { apiFetch, downloadFile, formatKhr, formatUsd } from "@/lib/api";
import { getLocale, tr, tStatus } from "@/lib/i18n";

const PERIODS = ["TODAY", "7D", "MTD", "YTD"] as const;

export default function DashboardPage() {
  const { user, loading: authLoading } = useAuth();
  const [period, setPeriod] = useState<(typeof PERIODS)[number]>("MTD");
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!user) return;
    setLoading(true);
    apiFetch(`/dashboard/summary?period=${period}`)
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [user, period]);

  if (authLoading || !user) return <DashboardSkeleton />;

  const statusTone = (st: string) => {
    if (st === "available" || st === "checked_in" || st === "completed" || st === "paid") return "success";
    if (st === "confirmed" || st === "preparing") return "info";
    if (st === "cleaning" || st === "pending" || st === "partially_paid") return "warning";
    if (st === "occupied" || st === "maintenance" || st === "cancelled" || st === "auto_released") return "danger";
    return "neutral";
  };

  return (
    <AppShell>
      <PageHeader
        icon={LayoutDashboard}
        title="Executive Dashboard"
        subtitle="Real-time venue occupancy, split-hall revenue, pantry queue and IT support SLAs"
        action={
          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex h-9 rounded-xl border border-border bg-card-muted p-0.5">
              {PERIODS.map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => setPeriod(p)}
                  className={`px-2.5 rounded-lg text-xs font-medium cursor-pointer ${
                    period === p ? "bg-card text-text shadow-xs" : "text-text-muted hover:text-text"
                  }`}
                >
                  {p}
                </button>
              ))}
            </div>
            <button
              type="button"
              onClick={() => downloadFile(`/bookings/beo/daily-pdf?locale=${getLocale()}`, "daily-beo.pdf")}
              className="h-9 px-3 rounded-xl border border-border bg-card hover:bg-card-muted text-xs font-medium text-text flex items-center gap-1.5 whitespace-nowrap cursor-pointer"
            >
              <Download className="w-3.5 h-3.5" />
              {tr("Daily BEO PDF")}
            </button>
            <Link
              href="/bookings?new=1"
              className="h-9 px-3 rounded-xl bg-primary text-primary-fg hover:opacity-95 text-xs font-medium flex items-center gap-1.5 whitespace-nowrap"
            >
              <Plus className="w-3.5 h-3.5" />
              {tr("New Booking")}
            </Link>
          </div>
        }
      />

      {loading || !data ? (
        <DashboardSkeleton />
      ) : (
        <div className="space-y-5">
          {/* 5 KPI Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            <StatCard
              label="Total Bookings"
              value={data.kpis.bookings_count}
              subvalue={`${period} window`}
              icon={CalendarDays}
              accent="primary"
            />
            <StatCard
              label="Room Occupancy"
              value={`${data.kpis.occupancy_pct}%`}
              subvalue={`${data.live_rooms.length} active spaces`}
              icon={Activity}
              accent="info"
            />
            <StatCard
              label="Gross Revenue"
              value={formatUsd(data.kpis.revenue_usd)}
              subvalue={formatKhr(data.kpis.revenue_khr)}
              icon={DollarSign}
              accent="success"
            />
            <StatCard
              label="Pending Pantry"
              value={data.kpis.pending_pantry}
              subvalue="Active prep queue"
              icon={Coffee}
              accent="warning"
            />
            <StatCard
              label="Open IT Tickets"
              value={data.kpis.open_tickets}
              subvalue={`${data.kpis.pending_it_checks} pre-checks`}
              icon={Headphones}
              accent={data.kpis.open_tickets > 0 ? "danger" : "success"}
            />
          </div>

          {/* Recharts Trend + Revenue Mix */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <div className="lg:col-span-2">
              <Section title="Revenue & Catering Trend" description="6-month dual-series revenue trajectory in USD">
                <TrendChart data={data.trend || []} />
              </Section>
            </div>
            <Section title="Revenue Mix" description="Venue rental vs catering vs AV add-ons">
              <DonutChart data={data.revenue_mix || []} />
              <div className="mt-2 space-y-1.5">
                {(data.revenue_mix || []).map((item: any) => (
                  <div key={item.name} className="flex items-center justify-between text-xs">
                    <span className="text-text-muted khmer-safe">{tr(item.name)}</span>
                    <span className="font-semibold text-text tabular-nums">{formatUsd(item.value)}</span>
                  </div>
                ))}
              </div>
            </Section>
          </div>

          {/* Live Room Board & Operational Alerts */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <div className="lg:col-span-2">
              <Section title="Live Room & Split-Hall Status" description="Real-time operational readiness across rooms">
                <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-3">
                  {(data.live_rooms || []).map((rm: any) => (
                    <div key={rm.id} className="p-3 rounded-xl border border-border bg-card-muted/30 flex flex-col justify-between gap-2">
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0">
                          <div className="text-xs font-semibold text-text truncate">{rm.name_en}</div>
                          <div className="text-[11px] text-text-muted truncate khmer-safe">
                            {rm.floor} • {rm.capacity} pax {rm.is_split_hall ? "• Split Hall" : ""}
                          </div>
                        </div>
                        <Badge tone={statusTone(rm.status)} dot>{tStatus(rm.status)}</Badge>
                      </div>
                      <div className="flex items-center justify-between text-[11px] text-text-muted pt-1.5 border-t border-border/60">
                        <span className="font-mono">{rm.code}</span>
                        <span className="text-primary font-medium">QR Ready</span>
                      </div>
                    </div>
                  ))}
                </div>
              </Section>
            </div>

            <Section title="Operational Alerts" description="Upcoming pantry deliveries and open IT tickets">
              <div className="space-y-2.5">
                {(data.alerts || []).map((al: any, idx: number) => (
                  <Link
                    key={idx}
                    href={al.link || "/dashboard"}
                    className="block p-3 rounded-xl border border-border hover:bg-card-muted/60 transition-colors"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="text-xs font-semibold text-text">{al.title}</div>
                      <AlertTriangle className="w-3.5 h-3.5 text-warning shrink-0" />
                    </div>
                    <div className="text-[11px] text-text-muted mt-0.5">{al.subtitle}</div>
                  </Link>
                ))}
                {(!data.alerts || data.alerts.length === 0) && (
                  <div className="py-8 text-center text-xs text-text-muted">{tr("No active alerts")}</div>
                )}
              </div>
            </Section>
          </div>

          {/* Recent Reservations */}
          <Section title="Recent Reservations" description="Latest venue and split-hall bookings" flush>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr>
                    <Th>Booking No</Th>
                    <Th>Event</Th>
                    <Th>Room</Th>
                    <Th>Slot</Th>
                    <Th align="right">Guests</Th>
                    <Th align="right">Total USD</Th>
                    <Th align="right">Total KHR</Th>
                    <Th>Status</Th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {(data.recent_bookings || []).map((b: any) => (
                    <tr key={b.id} className="hover:bg-card-muted/40">
                      <td className="px-3.5 py-2.5 font-mono font-medium text-primary">{b.booking_no}</td>
                      <td className="px-3.5 py-2.5 font-medium text-text">{b.event_title}</td>
                      <td className="px-3.5 py-2.5 text-text-muted">{b.room_name}</td>
                      <td className="px-3.5 py-2.5 capitalize text-text-muted">{b.slot_type.replace("_", " ")}</td>
                      <td className="px-3.5 py-2.5 text-right tabular-nums">{b.headcount}</td>
                      <td className="px-3.5 py-2.5 text-right tabular-nums font-medium">{formatUsd(b.total_usd)}</td>
                      <td className="px-3.5 py-2.5 text-right tabular-nums text-text-muted">{formatKhr(b.total_khr)}</td>
                      <td className="px-3.5 py-2.5"><Badge tone={statusTone(b.status)} dot>{tStatus(b.status)}</Badge></td>
                    </tr>
                  ))}
                  {(!data.recent_bookings || data.recent_bookings.length === 0) && (
                    <TableEmpty colSpan={8} message="No bookings found" />
                  )}
                </tbody>
              </table>
            </div>
          </Section>
        </div>
      )}
    </AppShell>
  );
}
