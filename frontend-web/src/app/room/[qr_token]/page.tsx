"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { CheckCircle2, Coffee, Copy, Headphones, Info, Wifi, Wrench } from "lucide-react";
import { QRCodeSVG } from "qrcode.react";
import { LanguageSwitcher } from "@/components/language-switcher";
import { formatKhr, formatUsd, publicFetch } from "@/lib/api";
import { tr } from "@/lib/i18n";

const TECH_BUTTONS = [
  { type: "av_issue", label: "No Display / Projector", desc: "HDMI, projector or audio issue" },
  { type: "wifi", label: "Wi-Fi Connection Issue", desc: "Slow or disconnected guest Wi-Fi" },
  { type: "adapter", label: "Need Adapter / Cable", desc: "USB-C, HDMI or MacBook dongle" },
  { type: "ac_light", label: "AC / Lighting Adjust", desc: "Room temperature or dimmer control" },
  { type: "catering_issue", label: "Pantry / Water Refill", desc: "Request cups, napkins or cleanup" },
];

export default function TableQrHubPage() {
  const params = useParams();
  const qrToken = String(params?.qr_token || "");
  const [hub, setHub] = useState<any>(null);
  const [tab, setTab] = useState<"info" | "snacks" | "help">("info");
  const [cart, setCart] = useState<Record<string, number>>({});
  const [notes, setNotes] = useState("");
  const [feedback, setFeedback] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!qrToken) return;
    publicFetch(`/public/table-hub/${qrToken}`).then(setHub).catch((e) => setError(e.message));
  }, [qrToken]);

  const submitSnacks = async () => {
    const items = Object.entries(cart)
      .filter(([, q]) => q > 0)
      .map(([catering_item_id, qty]) => ({ catering_item_id, qty }));
    if (items.length === 0) return;
    setFeedback("");
    const res = await publicFetch(`/public/table-hub/${qrToken}/snacks`, {
      method: "POST",
      body: JSON.stringify({ items, dietary_notes: notes }),
    });
    setCart({});
    setNotes("");
    setFeedback(`Order ${res.order_no} sent to Pantry! Total: ${formatUsd(res.total_usd)}`);
  };

  const triggerHelp = async (issueType: string) => {
    setFeedback("");
    const res = await publicFetch(`/public/table-hub/${qrToken}/tech-help`, {
      method: "POST",
      body: JSON.stringify({ issue_type: issueType }),
    });
    setFeedback(`Ticket ${res.ticket_no} dispatched to IT & Pantry Telegram group!`);
  };

  if (error) {
    return <div className="min-h-screen flex items-center justify-center p-6 text-sm text-danger">{error}</div>;
  }

  if (!hub) {
    return <div className="min-h-screen p-6 max-w-md mx-auto"><div className="h-64 rounded-2xl skeleton-shimmer" /></div>;
  }

  return (
    <div className="min-h-screen bg-bg text-text pb-10">
      {/* GMS Deep-Emerald Mobile-First Header */}
      <div className="bg-[linear-gradient(150deg,oklch(0.3_0.06_175),oklch(0.22_0.045_195))] text-white px-4 py-5">
        <div className="max-w-md mx-auto flex items-start justify-between gap-3">
          <div>
            <div className="text-[11px] uppercase tracking-wider text-[oklch(0.84_0.12_80)] font-semibold">{hub.branch.name_en}</div>
            <h1 className="text-lg font-bold mt-0.5">{hub.room.name_en}</h1>
            <div className="text-xs text-white/75 khmer-safe">{hub.room.name_kh} • {hub.room.floor}</div>
          </div>
          <LanguageSwitcher />
        </div>
      </div>

      <div className="max-w-md mx-auto px-4 -mt-3 space-y-4">
        {/* 3-Tab Switcher */}
        <div className="grid grid-cols-3 gap-1.5 p-1 rounded-2xl bg-card border border-border shadow-sm">
          <button
            type="button"
            onClick={() => setTab("info")}
            className={`py-2.5 rounded-xl text-xs font-semibold flex flex-col items-center gap-1 cursor-pointer ${
              tab === "info" ? "bg-primary text-primary-fg" : "text-text-muted"
            }`}
          >
            <Info className="w-4 h-4" />
            {tr("Wi-Fi & Info")}
          </button>
          <button
            type="button"
            onClick={() => setTab("snacks")}
            className={`py-2.5 rounded-xl text-xs font-semibold flex flex-col items-center gap-1 cursor-pointer ${
              tab === "snacks" ? "bg-primary text-primary-fg" : "text-text-muted"
            }`}
          >
            <Coffee className="w-4 h-4" />
            {tr("Order Snacks")}
          </button>
          <button
            type="button"
            onClick={() => setTab("help")}
            className={`py-2.5 rounded-xl text-xs font-semibold flex flex-col items-center gap-1 cursor-pointer ${
              tab === "help" ? "bg-primary text-primary-fg" : "text-text-muted"
            }`}
          >
            <Headphones className="w-4 h-4" />
            {tr("Tech Help")}
          </button>
        </div>

        {feedback && (
          <div className="p-3.5 rounded-xl border border-success/30 bg-success-soft text-success text-xs font-medium flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{feedback}</span>
          </div>
        )}

        {/* Tab 1: Info & Guest Wi-Fi QR */}
        {tab === "info" && (
          <div className="space-y-4">
            <div className="rounded-2xl border border-border bg-card p-5 space-y-3">
              <div className="flex items-center gap-2 text-sm font-bold text-text">
                <Wifi className="w-4 h-4 text-primary" />
                {tr("Instant Guest Wi-Fi")}
              </div>
              <div className="p-3 rounded-xl bg-card-muted/60 space-y-1 text-xs">
                <div className="flex justify-between"><span className="text-text-muted">SSID:</span><span className="font-mono font-bold">{hub.wifi.ssid}</span></div>
                <div className="flex justify-between"><span className="text-text-muted">Password:</span><span className="font-mono font-bold">{hub.wifi.password}</span></div>
              </div>
              <div className="p-4 rounded-xl border border-dashed border-primary/40 bg-accent/30 text-center space-y-2.5">
                <div className="text-[11px] font-medium text-primary">{tr("Scan with Camera to Join Wi-Fi")}</div>
                <div className="inline-block p-3 rounded-xl bg-white border border-border">
                  <QRCodeSVG value={hub.wifi.qr_payload} size={156} level="M" />
                </div>
                <div className="font-mono text-[10px] break-all text-text-muted">{hub.wifi.qr_payload}</div>
                <button
                  type="button"
                  onClick={() => navigator.clipboard?.writeText(hub.wifi.password)}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-primary text-primary-fg text-xs font-semibold cursor-pointer"
                >
                  <Copy className="w-3.5 h-3.5" />
                  {tr("Copy Wi-Fi Password")}
                </button>
              </div>
            </div>

            {hub.current_booking && (
              <div className="rounded-2xl border border-border bg-card p-4 space-y-1">
                <div className="text-[11px] font-semibold text-success uppercase">{tr("Active Meeting")}</div>
                <div className="text-sm font-bold text-text">{hub.current_booking.event_title}</div>
                <div className="text-xs text-text-muted font-mono">{hub.current_booking.booking_no}</div>
              </div>
            )}
          </div>
        )}

        {/* Tab 2: Instant Snack Reorder */}
        {tab === "snacks" && (
          <div className="rounded-2xl border border-border bg-card p-4 space-y-3">
            <div className="text-xs font-semibold text-text khmer-safe">{tr("Instant Mid-Meeting Refreshments")}</div>
            <div className="divide-y divide-border">
              {(hub.instant_snacks || []).map((item: any) => {
                const qty = cart[item.id] || 0;
                return (
                  <div key={item.id} className="py-3 flex items-center justify-between gap-2">
                    <div>
                      <div className="text-xs font-semibold text-text">{item.name_en}</div>
                      <div className="text-[11px] text-text-muted khmer-safe">{item.name_kh}</div>
                      <div className="text-[11px] text-primary tabular-nums mt-0.5">
                        {formatUsd(item.unit_price_usd)} • {formatKhr(item.unit_price_khr)}
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => setCart((c) => ({ ...c, [item.id]: Math.max(0, (c[item.id] || 0) - 1) }))}
                        className="w-7 h-7 rounded-lg border border-border bg-card-muted font-bold cursor-pointer"
                      >
                        -
                      </button>
                      <span className="w-5 text-center text-xs font-bold tabular-nums">{qty}</span>
                      <button
                        type="button"
                        onClick={() => setCart((c) => ({ ...c, [item.id]: (c[item.id] || 0) + 1 }))}
                        className="w-7 h-7 rounded-lg bg-primary text-primary-fg font-bold cursor-pointer"
                      >
                        +
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
            <input
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder={tr("Dietary or ice notes (optional)")}
              className="w-full h-9 px-3 rounded-xl border border-border bg-card text-xs"
            />
            <button
              type="button"
              onClick={submitSnacks}
              className="w-full h-10 rounded-xl bg-primary text-primary-fg text-xs font-semibold cursor-pointer"
            >
              {tr("Send Order to Pantry")}
            </button>
          </div>
        )}

        {/* Tab 3: 1-Tap Tech Help */}
        {tab === "help" && (
          <div className="space-y-2.5">
            {TECH_BUTTONS.map((btn) => (
              <button
                key={btn.type}
                type="button"
                onClick={() => triggerHelp(btn.type)}
                className="w-full p-4 rounded-2xl border border-border bg-card hover:border-primary/50 text-left flex items-center justify-between gap-3 cursor-pointer"
              >
                <div>
                  <div className="text-xs font-bold text-text">{tr(btn.label)}</div>
                  <div className="text-[11px] text-text-muted">{tr(btn.desc)}</div>
                </div>
                <div className="w-9 h-9 rounded-xl bg-accent text-primary flex items-center justify-center shrink-0">
                  <Wrench className="w-4 h-4" />
                </div>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
