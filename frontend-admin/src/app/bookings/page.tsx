"use client";

import React, { useEffect, useState } from "react";
import { CalendarDays, CheckCircle2, Clock, Download, Grid3X3, List, Plus, RefreshCw, Users, XCircle } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Badge, FieldLabel, Input, Modal, PageHeader, Section, Select, TableEmpty, Th } from "@/components/ui";
import { apiFetch, downloadFile, formatKhr, formatUsd } from "@/lib/api";
import { getLocale, tr, tStatus } from "@/lib/i18n";

export default function BookingsPage() {
  const [viewMode, setViewMode] = useState<"list" | "calendar">("list");
  const [bookings, setBookings] = useState<any[]>([]);
  const [rooms, setRooms] = useState<any[]>([]);
  const [customers, setCustomers] = useState<any[]>([]);
  const [calDate, setCalDate] = useState(new Date().toISOString().slice(0, 10));
  const [calendar, setCalendar] = useState<any>(null);
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [createOpen, setCreateOpen] = useState(false);
  const [rescheduleTarget, setRescheduleTarget] = useState<any>(null);
  const [reschedForm, setReschedForm] = useState({ date: "", slot_type: "morning", room_id: "", reason: "Client reschedule" });
  const [attendeeBooking, setAttendeeBooking] = useState<any>(null);
  const [attendees, setAttendees] = useState<any[]>([]);
  const [attForm, setAttForm] = useState({ full_name: "", dietary_note: "" });
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  const [form, setForm] = useState({
    room_id: "",
    customer_id: "",
    event_title: "",
    slot_type: "morning",
    date: new Date(Date.now() + 86400000).toISOString().slice(0, 10),
    headcount: "10",
    layout_type: "boardroom",
    special_notes: "",
  });

  const load = async () => {
    const [bRes, rRes, cRes] = await Promise.all([
      apiFetch<{ items: any[] }>("/bookings"),
      apiFetch<{ items: any[] }>("/rooms"),
      apiFetch<{ items: any[] }>("/customers"),
    ]);
    setBookings(bRes.items || []);
    setRooms(rRes.items || []);
    setCustomers(cRes.items || []);
    if (!form.room_id && rRes.items?.[0]) setForm((f) => ({ ...f, room_id: rRes.items[0].id }));
    if (!form.customer_id && cRes.items?.[0]) setForm((f) => ({ ...f, customer_id: cRes.items[0].id }));
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  useEffect(() => {
    if (viewMode === "calendar") {
      apiFetch(`/bookings/calendar?target_date=${calDate}`).then(setCalendar).catch(() => {});
    }
  }, [viewMode, calDate, bookings]);

  const slotHours = (slot: string) => {
    const startH = slot === "afternoon" ? "13:00:00" : slot === "evening" ? "18:00:00" : "08:00:00";
    const endH = slot === "full_day" ? "17:00:00" : slot === "afternoon" ? "17:00:00" : slot === "evening" ? "22:00:00" : "12:00:00";
    return [startH, endH];
  };

  const createBooking = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setNotice("");
    const [startHour, endHour] = slotHours(form.slot_type);
    try {
      const res = await apiFetch<any>("/bookings", {
        method: "POST",
        body: JSON.stringify({
          room_id: form.room_id,
          customer_id: form.customer_id,
          event_title: form.event_title,
          slot_type: form.slot_type,
          start_time: `${form.date}T${startHour}+07:00`,
          end_time: `${form.date}T${endHour}+07:00`,
          headcount: Number(form.headcount),
          layout_type: form.layout_type,
          special_notes: form.special_notes,
        }),
      });
      setCreateOpen(false);
      setNotice(`Created ${res.booking_no} (Invoice ${res.invoice_no})`);
      await load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const submitReschedule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!rescheduleTarget) return;
    setError("");
    const [sH, eH] = slotHours(reschedForm.slot_type);
    try {
      const res = await apiFetch<any>(`/bookings/${rescheduleTarget.id}/reschedule`, {
        method: "POST",
        body: JSON.stringify({
          new_room_id: reschedForm.room_id || rescheduleTarget.room_id,
          new_start_time: `${reschedForm.date}T${sH}+07:00`,
          new_end_time: `${reschedForm.date}T${eH}+07:00`,
          reason: reschedForm.reason,
        }),
      });
      setRescheduleTarget(null);
      setNotice(`Rescheduled ${res.booking_no} (Fee delta: ${formatUsd(res.fee_delta_usd)})`);
      await load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const openAttendees = async (b: any) => {
    setAttendeeBooking(b);
    const res = await apiFetch<{ items: any[] }>(`/bookings/${b.id}/attendees`);
    setAttendees(res.items || []);
  };

  const addAttendee = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!attendeeBooking) return;
    await apiFetch(`/bookings/${attendeeBooking.id}/attendees`, {
      method: "POST",
      body: JSON.stringify(attForm),
    });
    setAttForm({ full_name: "", dietary_note: "" });
    const res = await apiFetch<{ items: any[] }>(`/bookings/${attendeeBooking.id}/attendees`);
    setAttendees(res.items || []);
  };

  const checkinAttendee = async (attId: string) => {
    await apiFetch(`/bookings/attendees/${attId}/checkin`, { method: "POST" });
    if (attendeeBooking) {
      const res = await apiFetch<{ items: any[] }>(`/bookings/${attendeeBooking.id}/attendees`);
      setAttendees(res.items || []);
    }
  };

  const runAction = async (id: string, action: "confirm" | "checkin" | "complete" | "cancel") => {
    setError("");
    try {
      await apiFetch(`/bookings/${id}/${action}`, {
        method: "POST",
        body: action === "cancel" ? JSON.stringify({ reason: "Cancelled by staff" }) : undefined,
      });
      await load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const runGhostSweep = async () => {
    const res = await apiFetch<{ released_count: number }>("/bookings/ghost-release/run", { method: "POST" });
    setNotice(`Ghost-release sweep completed: ${res.released_count} bookings auto-released`);
    await load();
  };

  const filtered = statusFilter === "ALL" ? bookings : bookings.filter((b) => b.status === statusFilter);
  const tone = (st: string) =>
    st === "checked_in" || st === "completed" ? "success" : st === "confirmed" ? "info" : st === "pending" ? "warning" : "danger";

  return (
    <AppShell>
      <PageHeader
        icon={CalendarDays}
        title="Reservations & BEO"
        subtitle="Split-hall Redis-locked scheduling, visual calendar, attendees, ghost release and BEO export"
        action={
          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex h-9 rounded-xl border border-border bg-card-muted p-0.5">
              <button
                type="button"
                onClick={() => setViewMode("list")}
                className={`px-2.5 rounded-lg text-xs font-medium flex items-center gap-1 cursor-pointer ${
                  viewMode === "list" ? "bg-card text-text shadow-xs" : "text-text-muted"
                }`}
              >
                <List className="w-3.5 h-3.5" /> {tr("List")}
              </button>
              <button
                type="button"
                onClick={() => setViewMode("calendar")}
                className={`px-2.5 rounded-lg text-xs font-medium flex items-center gap-1 cursor-pointer ${
                  viewMode === "calendar" ? "bg-card text-text shadow-xs" : "text-text-muted"
                }`}
              >
                <Grid3X3 className="w-3.5 h-3.5" /> {tr("Split-Hall Grid")}
              </button>
            </div>
            <button
              type="button"
              onClick={runGhostSweep}
              className="h-9 px-3 rounded-xl border border-border bg-card hover:bg-card-muted text-xs font-medium text-text flex items-center gap-1.5 cursor-pointer"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              {tr("Run Ghost-Release")}
            </button>
            <button
              type="button"
              onClick={() => downloadFile(`/bookings/beo/daily-pdf?locale=${getLocale()}`, "daily-beo.pdf")}
              className="h-9 px-3 rounded-xl border border-border bg-card hover:bg-card-muted text-xs font-medium text-text flex items-center gap-1.5 cursor-pointer"
            >
              <Download className="w-3.5 h-3.5" />
              {tr("Daily BEO PDF")}
            </button>
            <button
              type="button"
              onClick={() => setCreateOpen(true)}
              className="h-9 px-3 rounded-xl bg-primary text-primary-fg hover:opacity-95 text-xs font-medium flex items-center gap-1.5 cursor-pointer"
            >
              <Plus className="w-3.5 h-3.5" />
              {tr("New Reservation")}
            </button>
          </div>
        }
      />

      {notice && <div className="mb-4 p-3 rounded-xl border border-success/25 bg-success-soft text-success text-xs">{notice}</div>}
      {error && <div className="mb-4 p-3 rounded-xl border border-danger/25 bg-danger-soft text-danger text-xs">{error}</div>}

      {viewMode === "calendar" ? (
        <Section
          title="Visual Split-Hall Calendar Grid"
          description="Parent and child hall mutual exclusion locks shown in real time"
          actions={<Input type="date" value={calDate} onChange={(e) => setCalDate(e.target.value)} className="w-40" />}
          flush
        >
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr>
                  <Th>Room / Hall</Th>
                  <Th>Morning</Th>
                  <Th>Afternoon</Th>
                  <Th>Evening</Th>
                  <Th>Full Day</Th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {(calendar?.rows || []).map((row: any) => (
                  <tr key={row.room_id}>
                    <td className="px-3.5 py-2.5 whitespace-nowrap">
                      <div className="font-semibold text-text">{row.name_en}</div>
                      <div className="text-[11px] text-text-muted">{row.code} • {row.capacity} pax</div>
                    </td>
                    {["morning", "afternoon", "evening", "full_day"].map((sl) => {
                      const cell = row.slots?.[sl];
                      if (cell?.state === "booked") {
                        return (
                          <td key={sl} className="px-2 py-2">
                            <div className="p-2 rounded-lg border border-primary/30 bg-accent text-primary">
                              <div className="font-mono font-bold text-[10px]">{cell.booking_no}</div>
                              <div className="truncate font-medium">{cell.event_title}</div>
                            </div>
                          </td>
                        );
                      }
                      if (cell?.state === "split_locked") {
                        return (
                          <td key={sl} className="px-2 py-2">
                            <div className="p-2 rounded-lg border border-warning/30 bg-warning-soft text-warning text-[11px] font-medium">
                              {tr("Split-Hall Locked")} ({cell.booking_no})
                            </div>
                          </td>
                        );
                      }
                      return (
                        <td key={sl} className="px-2 py-2">
                          <div className="p-2 rounded-lg border border-success/20 bg-success-soft/50 text-success text-[11px]">
                            {tr("Available")}
                          </div>
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Section>
      ) : (
        <Section
          title="Reservation Schedule"
          description="Filter by lifecycle state or process host check-ins, reschedules and attendees"
          actions={
            <Select
              compact
              value={statusFilter}
              onChange={setStatusFilter}
              options={[
                { value: "ALL", label: "All Statuses" },
                { value: "pending", label: "Pending" },
                { value: "confirmed", label: "Confirmed" },
                { value: "checked_in", label: "Checked In" },
                { value: "completed", label: "Completed" },
                { value: "auto_released", label: "Auto Released" },
                { value: "cancelled", label: "Cancelled" },
              ]}
            />
          }
          flush
        >
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr>
                  <Th>Booking No</Th>
                  <Th>Event & Host</Th>
                  <Th>Room / Hall</Th>
                  <Th>Date & Slot</Th>
                  <Th align="right">Pax</Th>
                  <Th align="right">Total USD / KHR</Th>
                  <Th>Status</Th>
                  <Th align="right">Actions</Th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {filtered.map((b) => (
                  <tr key={b.id} className="hover:bg-card-muted/40">
                    <td className="px-3.5 py-2.5 font-mono font-semibold text-primary whitespace-nowrap">{b.booking_no}</td>
                    <td className="px-3.5 py-2.5">
                      <div className="font-medium text-text">{b.event_title}</div>
                      <div className="text-[11px] text-text-muted">{b.customer_name} {b.company_name ? `• ${b.company_name}` : ""}</div>
                    </td>
                    <td className="px-3.5 py-2.5 text-text whitespace-nowrap">
                      <div>{b.room_name_en}</div>
                      {b.parent_room_id && <span className="text-[10px] text-info">Split Hall</span>}
                    </td>
                    <td className="px-3.5 py-2.5 whitespace-nowrap">
                      <div className="tabular-nums">{b.start_time.slice(0, 10)}</div>
                      <div className="text-[11px] text-text-muted capitalize">{b.slot_type.replace("_", " ")}</div>
                    </td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums">{b.headcount}</td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums whitespace-nowrap">
                      <div className="font-semibold">{formatUsd(b.total_usd)}</div>
                      <div className="text-[11px] text-text-muted">{formatKhr(b.total_khr)}</div>
                    </td>
                    <td className="px-3.5 py-2.5"><Badge tone={tone(b.status)} dot>{tStatus(b.status)}</Badge></td>
                    <td className="px-3.5 py-2.5 text-right whitespace-nowrap space-x-1">
                      <button type="button" onClick={() => openAttendees(b)} className="px-2 py-1 rounded-md border border-border bg-card text-[11px] cursor-pointer">
                        <Users className="w-3 h-3 inline mr-0.5" />{tr("Roster")}
                      </button>
                      {(b.status === "pending" || b.status === "confirmed") && (
                        <button
                          type="button"
                          onClick={() => {
                            setRescheduleTarget(b);
                            setReschedForm({ date: b.start_time.slice(0, 10), slot_type: b.slot_type, room_id: b.room_id, reason: "Client reschedule" });
                          }}
                          className="px-2 py-1 rounded-md border border-border bg-card text-[11px] cursor-pointer"
                        >
                          {tr("Reschedule")}
                        </button>
                      )}
                      {(b.status === "confirmed" || b.status === "pending") && (
                        <button type="button" onClick={() => runAction(b.id, "checkin")} className="px-2 py-1 rounded-md bg-success-soft text-success text-[11px] font-medium cursor-pointer">
                          <CheckCircle2 className="w-3 h-3 inline mr-0.5" />
                          {tr("Check In")}
                        </button>
                      )}
                      {b.status === "checked_in" && (
                        <button type="button" onClick={() => runAction(b.id, "complete")} className="px-2 py-1 rounded-md bg-accent text-primary text-[11px] font-medium cursor-pointer">
                          <Clock className="w-3 h-3 inline mr-0.5" />
                          {tr("Complete")}
                        </button>
                      )}
                      {(b.status === "pending" || b.status === "confirmed") && (
                        <button type="button" onClick={() => runAction(b.id, "cancel")} className="px-2 py-1 rounded-md bg-danger-soft text-danger text-[11px] font-medium cursor-pointer">
                          <XCircle className="w-3 h-3 inline mr-0.5" />
                          {tr("Cancel")}
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
                {filtered.length === 0 && <TableEmpty colSpan={8} message="No bookings match the selected filter" />}
              </tbody>
            </table>
          </div>
        </Section>
      )}

      {/* New Booking Modal */}
      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Create Split-Hall Reservation">
        <form onSubmit={createBooking} className="space-y-3">
          <div><FieldLabel>Event Title</FieldLabel><Input required value={form.event_title} onChange={(e) => setForm({ ...form, event_title: e.target.value })} placeholder="Annual Executive Workshop" /></div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <FieldLabel>Room or Hall</FieldLabel>
              <Select value={form.room_id} onChange={(v) => setForm({ ...form, room_id: v })} options={rooms.map((r) => ({ value: r.id, label: `${r.name_en} (${r.capacity}p)` }))} />
            </div>
            <div>
              <FieldLabel>Customer / Host</FieldLabel>
              <Select value={form.customer_id} onChange={(v) => setForm({ ...form, customer_id: v })} options={customers.map((c) => ({ value: c.id, label: c.company_name || c.full_name }))} />
            </div>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div><FieldLabel>Event Date</FieldLabel><Input type="date" required value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} /></div>
            <div>
              <FieldLabel>Time Slot</FieldLabel>
              <Select
                value={form.slot_type}
                onChange={(v) => setForm({ ...form, slot_type: v })}
                options={[
                  { value: "morning", label: "Morning (08:00-12:00)" },
                  { value: "afternoon", label: "Afternoon (13:00-17:00)" },
                  { value: "evening", label: "Evening (18:00-22:00)" },
                  { value: "full_day", label: "Full Day (08:00-17:00)" },
                ]}
              />
            </div>
            <div><FieldLabel>Headcount</FieldLabel><Input type="number" min={1} required value={form.headcount} onChange={(e) => setForm({ ...form, headcount: e.target.value })} /></div>
          </div>
          <div><FieldLabel>Special & Dietary Notes</FieldLabel><Input value={form.special_notes} onChange={(e) => setForm({ ...form, special_notes: e.target.value })} placeholder="Layout or catering notes" /></div>
          <div className="pt-2 flex justify-end gap-2">
            <button type="button" onClick={() => setCreateOpen(false)} className="h-9 px-3 rounded-lg border border-border text-xs cursor-pointer">{tr("Cancel")}</button>
            <button type="submit" className="h-9 px-4 rounded-lg bg-primary text-primary-fg text-xs font-semibold cursor-pointer">{tr("Lock & Create Booking")}</button>
          </div>
        </form>
      </Modal>

      {/* Reschedule Modal */}
      <Modal open={Boolean(rescheduleTarget)} onClose={() => setRescheduleTarget(null)} title="Reschedule Reservation">
        <form onSubmit={submitReschedule} className="space-y-3">
          <div>
            <FieldLabel>Room or Hall</FieldLabel>
            <Select value={reschedForm.room_id} onChange={(v) => setReschedForm({ ...reschedForm, room_id: v })} options={rooms.map((r) => ({ value: r.id, label: `${r.name_en} (${r.capacity}p)` }))} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div><FieldLabel>Event Date</FieldLabel><Input type="date" required value={reschedForm.date} onChange={(e) => setReschedForm({ ...reschedForm, date: e.target.value })} /></div>
            <div>
              <FieldLabel>Time Slot</FieldLabel>
              <Select
                value={reschedForm.slot_type}
                onChange={(v) => setReschedForm({ ...reschedForm, slot_type: v })}
                options={[
                  { value: "morning", label: "Morning (08:00-12:00)" },
                  { value: "afternoon", label: "Afternoon (13:00-17:00)" },
                  { value: "evening", label: "Evening (18:00-22:00)" },
                  { value: "full_day", label: "Full Day (08:00-17:00)" },
                ]}
              />
            </div>
          </div>
          <div><FieldLabel>Reason</FieldLabel><Input required value={reschedForm.reason} onChange={(e) => setReschedForm({ ...reschedForm, reason: e.target.value })} placeholder="Reschedule reason" /></div>
          <div className="pt-2 flex justify-end gap-2">
            <button type="button" onClick={() => setRescheduleTarget(null)} className="h-9 px-3 rounded-lg border border-border text-xs cursor-pointer">{tr("Cancel")}</button>
            <button type="submit" className="h-9 px-4 rounded-lg bg-primary text-primary-fg text-xs font-semibold cursor-pointer">{tr("Confirm Reschedule")}</button>
          </div>
        </form>
      </Modal>

      {/* Attendee Roster Modal */}
      <Modal open={Boolean(attendeeBooking)} onClose={() => setAttendeeBooking(null)} title={`Attendee Roster (${attendeeBooking?.booking_no || ""})`}>
        <div className="space-y-4">
          <form onSubmit={addAttendee} className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <Input required value={attForm.full_name} onChange={(e) => setAttForm({ ...attForm, full_name: e.target.value })} placeholder="Attendee name" />
            <Input value={attForm.dietary_note} onChange={(e) => setAttForm({ ...attForm, dietary_note: e.target.value })} placeholder="Dietary note" />
            <button type="submit" className="h-9 rounded-lg bg-primary text-primary-fg text-xs font-semibold cursor-pointer">{tr("Add Attendee")}</button>
          </form>
          <div className="divide-y divide-border border border-border rounded-xl overflow-hidden">
            {attendees.map((a) => (
              <div key={a.id} className="px-3 py-2 flex items-center justify-between text-xs">
                <div>
                  <div className="font-medium text-text">{a.full_name}</div>
                  {a.dietary_note && <div className="text-[11px] text-warning">{a.dietary_note}</div>}
                </div>
                {a.checked_in ? (
                  <Badge tone="success" dot>Checked In</Badge>
                ) : (
                  <button type="button" onClick={() => checkinAttendee(a.id)} className="px-2 py-1 rounded-md bg-success-soft text-success text-[11px] font-medium cursor-pointer">
                    {tr("Check In")}
                  </button>
                )}
              </div>
            ))}
            {attendees.length === 0 && <div className="p-4 text-center text-xs text-text-muted">{tr("No attendees registered yet")}</div>}
          </div>
        </div>
      </Modal>
    </AppShell>
  );
}
