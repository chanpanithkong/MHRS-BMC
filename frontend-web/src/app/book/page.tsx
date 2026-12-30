"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { CalendarCheck, CheckCircle2, Coffee, Monitor, QrCode, Sparkles } from "lucide-react";
import { QRCodeSVG } from "qrcode.react";
import { PublicShell } from "@/components/public-shell";
import { formatKhr, formatUsd, publicFetch } from "@/lib/api";
import { tr } from "@/lib/i18n";

export default function BookVenuePage() {
  const [storefront, setStorefront] = useState<any>(null);
  const [form, setForm] = useState({
    branch_id: "",
    room_id: "",
    event_title: "",
    slot_type: "morning",
    date: new Date(Date.now() + 86400000 * 2).toISOString().slice(0, 10),
    headcount: "10",
    host_name: "",
    company_name: "",
    phone: "+855 12 ",
    email: "",
    special_notes: "",
    khqr_currency: "USD",
  });
  const [catQty, setCatQty] = useState<Record<string, number>>({});
  const [eqQty, setEqQty] = useState<Record<string, number>>({});
  const [result, setResult] = useState<any>(null);
  const [settled, setSettled] = useState<any>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    publicFetch("/public/storefront")
      .then((sf) => {
        setStorefront(sf);
        if (sf.branches?.[0]) {
          const firstB = sf.branches[0].id;
          const firstRoom = sf.rooms?.find((r: any) => r.branch_id === firstB) || sf.rooms?.[0];
          const safePax = firstRoom ? Math.min(10, firstRoom.capacity) : 10;
          setForm((f) => ({
            ...f,
            branch_id: f.branch_id || firstB,
            room_id: f.room_id || firstRoom?.id || "",
            headcount: String(safePax),
          }));
        }
      })
      .catch(() => {});
  }, []);

  const rooms = (storefront?.rooms || []).filter((r: any) => !form.branch_id || r.branch_id === form.branch_id);
  const selectedRoom = rooms.find((r: any) => r.id === form.room_id);
  const branchCatering = (storefront?.catering_items || []).filter((c: any) => !form.branch_id || c.branch_id === form.branch_id);
  const branchEquip = (storefront?.equipment_items || []).filter((e: any) => !form.branch_id || e.branch_id === form.branch_id);

  const handleRoomChange = (roomId: string) => {
    const rm = rooms.find((r: any) => r.id === roomId);
    const cur = Number(form.headcount || 1);
    const capped = rm ? Math.min(cur, rm.capacity) : cur;
    setForm({ ...form, room_id: roomId, headcount: String(Math.max(1, capped)) });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    const startH = form.slot_type === "afternoon" ? "13:00:00" : form.slot_type === "evening" ? "18:00:00" : "08:00:00";
    const endH = form.slot_type === "full_day" ? "17:00:00" : form.slot_type === "afternoon" ? "17:00:00" : form.slot_type === "evening" ? "22:00:00" : "12:00:00";

    const catering_items = Object.entries(catQty)
      .filter(([, q]) => q > 0)
      .map(([catering_item_id, qty]) => ({ catering_item_id, qty }));
    const equipment_items = Object.entries(eqQty)
      .filter(([, q]) => q > 0)
      .map(([equipment_item_id, qty]) => ({ equipment_item_id, qty }));

    try {
      const res = await publicFetch("/public/bookings", {
        method: "POST",
        body: JSON.stringify({
          branch_id: form.branch_id,
          room_id: form.room_id,
          event_title: form.event_title,
          slot_type: form.slot_type,
          start_time: `${form.date}T${startH}+07:00`,
          end_time: `${form.date}T${endH}+07:00`,
          headcount: Number(form.headcount),
          host_name: form.host_name,
          company_name: form.company_name,
          phone: form.phone,
          email: form.email,
          special_notes: form.special_notes,
          catering_items,
          equipment_items,
          khqr_currency: form.khqr_currency,
        }),
      });
      setResult(res);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const simulateDeposit = async () => {
    if (!result?.khqr?.id) return;
    const res = await publicFetch(`/public/khqr/${result.khqr.id}/simulate`, { method: "POST" });
    setSettled(res);
  };

  return (
    <PublicShell contact={storefront?.contact}>
      <div className="max-w-3xl mx-auto px-4 py-8 space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-text flex items-center gap-2 khmer-safe">
            <CalendarCheck className="w-6 h-6 text-primary" />
            {tr("Reserve Your Venue")}
          </h1>
          <p className="text-xs text-text-muted mt-1 khmer-safe">
            {tr("Instant Redis split-hall locking with 30% Bakong KHQR deposit confirmation")}
          </p>
        </div>

        {error && <div className="p-3.5 rounded-xl border border-danger/30 bg-danger-soft text-danger text-xs">{error}</div>}

        {!result ? (
          <form onSubmit={handleSubmit} className="rounded-2xl border border-border bg-card p-6 space-y-5 shadow-xs">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <div className="text-xs font-medium text-text-muted mb-1">{tr("Branch")}</div>
                <select
                  value={form.branch_id}
                  onChange={(e) => {
                    const bid = e.target.value;
                    const firstR = (storefront?.rooms || []).find((r: any) => r.branch_id === bid);
                    setForm({
                      ...form,
                      branch_id: bid,
                      room_id: firstR?.id || "",
                      headcount: String(firstR ? Math.min(10, firstR.capacity) : 10),
                    });
                    setCatQty({});
                    setEqQty({});
                  }}
                  className="w-full h-10 px-3 rounded-xl border border-border bg-card text-xs text-text"
                >
                  {(storefront?.branches || []).map((b: any) => (
                    <option key={b.id} value={b.id}>{b.name_en}</option>
                  ))}
                </select>
              </div>
              <div>
                <div className="text-xs font-medium text-text-muted mb-1">{tr("Room or Split Hall")}</div>
                <select
                  value={form.room_id}
                  onChange={(e) => handleRoomChange(e.target.value)}
                  className="w-full h-10 px-3 rounded-xl border border-border bg-card text-xs text-text"
                >
                  {rooms.map((r: any) => (
                    <option key={r.id} value={r.id}>{r.name_en} (max {r.capacity} pax — {formatUsd(r.half_day_rate_usd)})</option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <div className="text-xs font-medium text-text-muted mb-1">{tr("Event Title")}</div>
              <input
                required
                value={form.event_title}
                onChange={(e) => setForm({ ...form, event_title: e.target.value })}
                placeholder={tr("e.g. Quarterly Strategy Meeting")}
                className="w-full h-10 px-3 rounded-xl border border-border bg-card text-xs text-text"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 items-end">
              <div>
                <div className="text-xs font-medium text-text-muted mb-1">{tr("Date")}</div>
                <input
                  type="date"
                  required
                  value={form.date}
                  onChange={(e) => setForm({ ...form, date: e.target.value })}
                  className="w-full h-10 px-3 rounded-xl border border-border bg-card text-xs text-text"
                />
              </div>
              <div>
                <div className="text-xs font-medium text-text-muted mb-1">{tr("Time Slot")}</div>
                <select
                  value={form.slot_type}
                  onChange={(e) => setForm({ ...form, slot_type: e.target.value })}
                  className="w-full h-10 px-3 rounded-xl border border-border bg-card text-xs text-text"
                >
                  <option value="morning">{tr("Morning (08:00-12:00)")}</option>
                  <option value="afternoon">{tr("Afternoon (13:00-17:00)")}</option>
                  <option value="evening">{tr("Evening (18:00-22:00)")}</option>
                  <option value="full_day">{tr("Full Day (08:00-17:00)")}</option>
                </select>
              </div>
              <div>
                <div className="text-xs font-medium text-text-muted mb-1">
                  {tr("Guests")} {selectedRoom ? `(max ${selectedRoom.capacity})` : ""}
                </div>
                <input
                  type="number"
                  min={1}
                  max={selectedRoom?.capacity || 200}
                  required
                  value={form.headcount}
                  onChange={(e) => setForm({ ...form, headcount: e.target.value })}
                  className="w-full h-10 px-3 rounded-xl border border-border bg-card text-xs text-text"
                />
              </div>
            </div>

            {/* Optional Pre-Order Catering & AV Add-Ons */}
            {branchCatering.length > 0 && (
              <div className="p-4 rounded-xl border border-border bg-card-muted/30 space-y-2.5">
                <div className="text-xs font-semibold text-text flex items-center gap-1.5">
                  <Coffee className="w-3.5 h-3.5 text-primary" /> {tr("Optional Pre-Order Catering")}
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {branchCatering.slice(0, 4).map((c: any) => (
                    <div key={c.id} className="p-2.5 rounded-lg bg-card border border-border flex items-center justify-between gap-2 text-xs">
                      <div className="min-w-0">
                        <div className="font-medium truncate">{c.name_en}</div>
                        <div className="text-[11px] text-text-muted">{formatUsd(c.unit_price_usd)} • min {c.min_qty}</div>
                      </div>
                      <input
                        type="number"
                        min={0}
                        step={c.min_qty > 1 ? c.min_qty : 1}
                        value={catQty[c.id] || 0}
                        onChange={(e) => setCatQty({ ...catQty, [c.id]: Math.max(0, Number(e.target.value)) })}
                        className="w-16 h-8 px-2 rounded-lg border border-border text-xs text-right tabular-nums"
                      />
                    </div>
                  ))}
                </div>
              </div>
            )}

            {branchEquip.length > 0 && (
              <div className="p-4 rounded-xl border border-border bg-card-muted/30 space-y-2.5">
                <div className="text-xs font-semibold text-text flex items-center gap-1.5">
                  <Monitor className="w-3.5 h-3.5 text-primary" /> {tr("Optional AV & Digital Equipment")}
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {branchEquip.slice(0, 4).map((eq: any) => (
                    <div key={eq.id} className="p-2.5 rounded-lg bg-card border border-border flex items-center justify-between gap-2 text-xs">
                      <div className="min-w-0">
                        <div className="font-medium truncate">{eq.name_en}</div>
                        <div className="text-[11px] text-text-muted">{formatUsd(eq.hourly_fee_usd)}/hr</div>
                      </div>
                      <input
                        type="number"
                        min={0}
                        max={eq.total_qty}
                        value={eqQty[eq.id] || 0}
                        onChange={(e) => setEqQty({ ...eqQty, [eq.id]: Math.max(0, Number(e.target.value)) })}
                        className="w-16 h-8 px-2 rounded-lg border border-border text-xs text-right tabular-nums"
                      />
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <div className="text-xs font-medium text-text-muted mb-1">{tr("Host Full Name")}</div>
                <input
                  required
                  value={form.host_name}
                  onChange={(e) => setForm({ ...form, host_name: e.target.value })}
                  placeholder={tr("Your name")}
                  className="w-full h-10 px-3 rounded-xl border border-border bg-card text-xs text-text"
                />
              </div>
              <div>
                <div className="text-xs font-medium text-text-muted mb-1">{tr("Company / Organization")}</div>
                <input
                  value={form.company_name}
                  onChange={(e) => setForm({ ...form, company_name: e.target.value })}
                  placeholder={tr("Optional")}
                  className="w-full h-10 px-3 rounded-xl border border-border bg-card text-xs text-text"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 items-end">
              <div>
                <div className="text-xs font-medium text-text-muted mb-1">{tr("Cambodia Phone")}</div>
                <input
                  required
                  value={form.phone}
                  onChange={(e) => setForm({ ...form, phone: e.target.value })}
                  placeholder="+855 12 884 210"
                  className="w-full h-10 px-3 rounded-xl border border-border bg-card text-xs text-text"
                />
              </div>
              <div>
                <div className="text-xs font-medium text-text-muted mb-1">{tr("KHQR Settlement Currency")}</div>
                <select
                  value={form.khqr_currency}
                  onChange={(e) => setForm({ ...form, khqr_currency: e.target.value })}
                  className="w-full h-10 px-3 rounded-xl border border-border bg-card text-xs text-text"
                >
                  <option value="USD">USD ($)</option>
                  <option value="KHR">KHR (៛)</option>
                </select>
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full h-11 rounded-xl bg-primary text-primary-fg text-xs font-semibold flex items-center justify-center gap-2 hover:opacity-95 disabled:opacity-50 cursor-pointer"
            >
              <Sparkles className="w-4 h-4" />
              {submitting ? tr("Locking Slot...") : tr("Lock Room & Generate Bakong KHQR")}
            </button>
          </form>
        ) : (
          <div className="rounded-2xl border border-border bg-card p-6 space-y-5 text-center shadow-xs">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-info-soft text-info text-xs font-semibold">
              <QrCode className="w-4 h-4" />
              {tr("Booking Held")}: {result.booking.booking_no}
            </div>
            <div>
              <div className="text-xs text-text-muted">{tr("30% Deposit Due via Bakong KHQR")}</div>
              <div className="text-3xl font-bold text-text tabular-nums mt-1">{formatUsd(result.booking.deposit_usd)}</div>
              <div className="text-xs text-text-muted tabular-nums">
                {tr("Full Total")}: {formatUsd(result.booking.total_usd)} ({formatKhr(result.booking.total_khr)})
              </div>
            </div>

            {!settled ? (
              <div className="space-y-3">
                <div className="inline-block p-4 rounded-2xl bg-white border border-border shadow-xs">
                  <QRCodeSVG value={result.khqr.qr_payload} size={184} level="M" />
                </div>
                <div className="text-[11px] font-mono text-text-muted">MD5: {result.khqr.md5_hash}</div>
                <button
                  type="button"
                  onClick={simulateDeposit}
                  className="w-full h-11 rounded-xl bg-success text-white text-xs font-semibold flex items-center justify-center gap-2 cursor-pointer"
                >
                  <CheckCircle2 className="w-4 h-4" />
                  {tr("Simulate Bakong KHQR Payment (Sandbox)")}
                </button>
              </div>
            ) : (
              <div className="p-4 rounded-xl border border-success/30 bg-success-soft text-success space-y-2">
                <div className="text-sm font-bold flex items-center justify-center gap-1.5">
                  <CheckCircle2 className="w-5 h-5" />
                  {tr("Booking Confirmed")} ({settled.payment_no})
                </div>
                <div className="text-xs">
                  {tr("Host Check-In Token")}: <span className="font-mono font-bold">{result.booking.checkin_token}</span>
                </div>
                <div className="pt-2">
                  <Link
                    href={`/brief/${result.booking.brief_share_token}`}
                    className="inline-flex h-9 px-4 rounded-lg bg-primary text-primary-fg text-xs font-semibold items-center"
                  >
                    {tr("Open Digital Meeting Brief")}
                  </Link>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </PublicShell>
  );
}
