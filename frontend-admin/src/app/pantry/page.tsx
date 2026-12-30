"use client";

import React, { useEffect, useState } from "react";
import { BellRing, Check, Coffee, Play } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Badge, PageHeader, Section, TableEmpty, Th } from "@/components/ui";
import { apiFetch, formatUsd } from "@/lib/api";
import { tr, tStatus } from "@/lib/i18n";

export default function PantryPage() {
  const [orders, setOrders] = useState<any[]>([]);
  const [menu, setMenu] = useState<any[]>([]);
  const [notice, setNotice] = useState("");

  const load = async () => {
    const [qRes, mRes] = await Promise.all([
      apiFetch<{ items: any[] }>("/catering/pantry-queue"),
      apiFetch<{ items: any[] }>("/catering/items"),
    ]);
    setOrders(qRes.items || []);
    setMenu(mRes.items || []);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const transition = async (id: string, status: string) => {
    await apiFetch(`/catering/orders/${id}/transition`, {
      method: "POST",
      body: JSON.stringify({ status }),
    });
    await load();
  };

  const runAlerts = async () => {
    const res = await apiFetch<{ alerts_dispatched: number }>("/catering/alerts/run", { method: "POST" });
    setNotice(`Dispatched ${res.alerts_dispatched} pantry Telegram prep alerts`);
    await load();
  };

  return (
    <AppShell>
      <PageHeader
        icon={Coffee}
        title="Pantry & Catering Queue"
        subtitle="Live preparation queue sorted by serve time with 30-minute Telegram alerts and Table QR reorders"
        action={
          <button
            type="button"
            onClick={runAlerts}
            className="h-9 px-3 rounded-xl bg-primary text-primary-fg text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            <BellRing className="w-3.5 h-3.5" />
            {tr("Trigger 30-Min Alerts")}
          </button>
        }
      />

      {notice && <div className="mb-4 p-3 rounded-xl border border-success/25 bg-success-soft text-success text-xs">{notice}</div>}

      <div className="space-y-5">
        <Section title="Live Pantry Queue" description="Pre-orders and instant In-Room Table QR snack orders" flush>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr>
                  <Th>Order No</Th>
                  <Th>Room</Th>
                  <Th>Source</Th>
                  <Th>Items & Dietary Notes</Th>
                  <Th>Serve Time</Th>
                  <Th align="right">Total USD</Th>
                  <Th>Status</Th>
                  <Th align="right">Actions</Th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {orders.map((o) => (
                  <tr key={o.id} className="hover:bg-card-muted/40">
                    <td className="px-3.5 py-2.5 font-mono font-semibold text-primary">{o.order_no}</td>
                    <td className="px-3.5 py-2.5 font-medium text-text">{o.room_name_en}</td>
                    <td className="px-3.5 py-2.5">
                      <Badge tone={o.order_source === "table_qr" ? "warning" : "info"}>
                        {o.order_source === "table_qr" ? "Table QR" : "Pre-Order"}
                      </Badge>
                    </td>
                    <td className="px-3.5 py-2.5">
                      <div className="text-text">{(o.lines || []).map((l: any) => `${l.qty}× ${l.name}`).join(", ")}</div>
                      {o.dietary_notes && <div className="text-[11px] text-warning font-medium">{o.dietary_notes}</div>}
                    </td>
                    <td className="px-3.5 py-2.5 tabular-nums whitespace-nowrap">{o.serve_time.replace("T", " ").slice(0, 16)}</td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums font-medium">{formatUsd(o.total_usd)}</td>
                    <td className="px-3.5 py-2.5">
                      <Badge tone={o.status === "delivered" ? "success" : o.status === "preparing" ? "info" : "warning"} dot>
                        {tStatus(o.status)}
                      </Badge>
                    </td>
                    <td className="px-3.5 py-2.5 text-right whitespace-nowrap space-x-1">
                      {o.status === "pending" && (
                        <button type="button" onClick={() => transition(o.id, "preparing")} className="px-2.5 py-1 rounded-md bg-info-soft text-info text-[11px] font-medium cursor-pointer">
                          <Play className="w-3 h-3 inline mr-0.5" />
                          {tr("Start Prep")}
                        </button>
                      )}
                      {o.status === "preparing" && (
                        <button type="button" onClick={() => transition(o.id, "delivered")} className="px-2.5 py-1 rounded-md bg-success-soft text-success text-[11px] font-medium cursor-pointer">
                          <Check className="w-3 h-3 inline mr-0.5" />
                          {tr("Mark Delivered")}
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
                {orders.length === 0 && <TableEmpty colSpan={8} message="No active pantry orders" />}
              </tbody>
            </table>
          </div>
        </Section>

        <Section title="Bilingual Catering Menu & Lead Times" description="Items with Table QR enabled are orderable mid-meeting" flush>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr>
                  <Th>Code</Th>
                  <Th>Item (EN / KH)</Th>
                  <Th>Category</Th>
                  <Th align="right">Price USD</Th>
                  <Th align="right">Min Qty</Th>
                  <Th align="right">Lead Time</Th>
                  <Th>Table QR</Th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {menu.map((m) => (
                  <tr key={m.id}>
                    <td className="px-3.5 py-2.5 font-mono text-text-muted">{m.code}</td>
                    <td className="px-3.5 py-2.5">
                      <div className="font-medium text-text">{m.name_en}</div>
                      <div className="text-[11px] text-text-muted khmer-safe">{m.name_kh}</div>
                    </td>
                    <td className="px-3.5 py-2.5 capitalize text-text-muted">{m.category.replace("_", " ")}</td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums font-medium">{formatUsd(m.unit_price_usd)}</td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums">{m.min_qty}</td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums">{m.lead_time_mins}m</td>
                    <td className="px-3.5 py-2.5">
                      <Badge tone={m.table_qr_enabled ? "success" : "neutral"}>
                        {m.table_qr_enabled ? "Instant QR" : "Pre-Order Only"}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Section>
      </div>
    </AppShell>
  );
}
