"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { CheckCircle2, DoorOpen, Download, ExternalLink, FileText, Monitor, Plus, Users, Wrench } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Badge, FieldLabel, Input, Modal, PageHeader, Section, TableEmpty, Th } from "@/components/ui";
import { apiFetch, downloadFile, formatUsd } from "@/lib/api";
import { getLocale, tr, tStatus } from "@/lib/i18n";

const META: Record<string, { title: string; subtitle: string; endpoint: string; icon: any }> = {
  rooms: {
    title: "Rooms & Split Halls",
    subtitle: "Manage meeting rooms, parent/child split halls, maintenance blocks, pricing rules and Table QR cards",
    endpoint: "/rooms",
    icon: DoorOpen,
  },
  customers: {
    title: "Customers & Corporate Hosts",
    subtitle: "Corporate accounts, VIP discounts, TIN tax IDs, secondary contacts and billing statements",
    endpoint: "/customers",
    icon: Users,
  },
  equipment: {
    title: "AV & Digital Equipment",
    subtitle: "Fixed room projectors, portable AV rental pool and hardware maintenance logs",
    endpoint: "/equipment/items",
    icon: Monitor,
  },
};

export default function OpsResourcePage() {
  const params = useParams();
  const resource = String(params?.resource || "rooms");
  const cfg = META[resource] || META.rooms;

  const [items, setItems] = useState<any[]>([]);
  const [maintBlocks, setMaintBlocks] = useState<any[]>([]);
  const [pricingRules, setPricingRules] = useState<any[]>([]);
  const [eqMaint, setEqMaint] = useState<any[]>([]);
  const [statement, setStatement] = useState<any>(null);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState<Record<string, string>>({});

  const load = async () => {
    const res = await apiFetch<{ items: any[] }>(cfg.endpoint);
    setItems(res.items || []);
    if (resource === "rooms") {
      const [mRes, pRes] = await Promise.all([
        apiFetch<{ items: any[] }>("/rooms/maintenance-blocks"),
        apiFetch<{ items: any[] }>("/rooms/pricing-rules"),
      ]);
      setMaintBlocks(mRes.items || []);
      setPricingRules(pRes.items || []);
    } else if (resource === "equipment") {
      const em = await apiFetch<{ items: any[] }>("/equipment/maintenance-logs");
      setEqMaint(em.items || []);
    }
  };

  useEffect(() => {
    load().catch(() => {});
  }, [resource]);

  const setRoomStatus = async (id: string, status: string) => {
    await apiFetch(`/rooms/${id}/status?status=${status}`, { method: "POST" });
    await load();
  };

  const openStatement = async (custId: string) => {
    const res = await apiFetch(`/customers/${custId}/statement`);
    setStatement(res);
  };

  const resolveEqMaint = async (logId: string) => {
    await apiFetch(`/equipment/maintenance-logs/${logId}/resolve`, { method: "POST" });
    await load();
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (resource === "customers") {
      await apiFetch("/customers", {
        method: "POST",
        body: JSON.stringify({
          full_name: form.full_name,
          company_name: form.company_name || "",
          phone: form.phone,
          email: form.email || "",
          tax_id: form.tax_id || "",
        }),
      });
    } else if (resource === "rooms") {
      await apiFetch("/rooms", {
        method: "POST",
        body: JSON.stringify({
          code: form.code,
          name_en: form.name_en,
          name_kh: form.name_kh || form.name_en,
          floor: form.floor || "2F",
          capacity: Number(form.capacity || 20),
          half_day_rate_usd: Number(form.half_day_rate_usd || 150),
          full_day_rate_usd: Number(form.full_day_rate_usd || 280),
        }),
      });
    } else {
      await apiFetch("/equipment/items", {
        method: "POST",
        body: JSON.stringify({
          code: form.code,
          name_en: form.name_en,
          name_kh: form.name_kh || form.name_en,
          total_qty: Number(form.total_qty || 2),
          hourly_fee_usd: Number(form.hourly_fee_usd || 10),
        }),
      });
    }
    setOpen(false);
    setForm({});
    await load();
  };

  const webOrigin = typeof window !== "undefined" ? window.location.origin.replace(":8081", ":8080").replace(":3001", ":3000") : "http://localhost:8080";

  return (
    <AppShell>
      <PageHeader
        icon={cfg.icon}
        title={cfg.title}
        subtitle={cfg.subtitle}
        action={
          <button
            type="button"
            onClick={() => setOpen(true)}
            className="h-9 px-3 rounded-xl bg-primary text-primary-fg text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            {tr("Add Record")}
          </button>
        }
      />

      <div className="space-y-5">
        <Section title={cfg.title} flush>
          <div className="overflow-x-auto">
            {resource === "rooms" && (
              <table className="w-full text-xs">
                <thead>
                  <tr>
                    <Th>Code</Th>
                    <Th>Room / Hall (EN & KH)</Th>
                    <Th>Floor</Th>
                    <Th align="right">Capacity</Th>
                    <Th align="right">Half / Full Day</Th>
                    <Th>Status</Th>
                    <Th align="right">Table QR & Controls</Th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {items.map((r) => (
                    <tr key={r.id} className="hover:bg-card-muted/40">
                      <td className="px-3.5 py-2.5 font-mono text-primary font-semibold">{r.code}</td>
                      <td className="px-3.5 py-2.5">
                        <div className="font-medium text-text">{r.name_en}</div>
                        <div className="text-[11px] text-text-muted khmer-safe">{r.name_kh}</div>
                      </td>
                      <td className="px-3.5 py-2.5">{r.floor}</td>
                      <td className="px-3.5 py-2.5 text-right tabular-nums">{r.capacity}</td>
                      <td className="px-3.5 py-2.5 text-right tabular-nums whitespace-nowrap">
                        {formatUsd(r.half_day_rate_usd)} / {formatUsd(r.full_day_rate_usd)}
                      </td>
                      <td className="px-3.5 py-2.5">
                        <Badge tone={r.status === "available" ? "success" : r.status === "occupied" ? "danger" : "warning"} dot>
                          {tStatus(r.status)}
                        </Badge>
                      </td>
                      <td className="px-3.5 py-2.5 text-right whitespace-nowrap space-x-1">
                        {r.status !== "available" && (
                          <button type="button" onClick={() => setRoomStatus(r.id, "available")} className="px-2 py-1 rounded-md bg-success-soft text-success text-[11px] cursor-pointer">
                            {tr("Mark Available")}
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => downloadFile(`/rooms/${r.id}/qr-card-pdf?locale=${getLocale()}`, `table-qr-${r.code}.pdf`)}
                          className="px-2 py-1 rounded-md border border-border bg-card text-[11px] cursor-pointer"
                        >
                          <Download className="w-3 h-3 inline mr-0.5" />{tr("QR PDF")}
                        </button>
                        <a
                          href={`${webOrigin}/en/room/${r.qr_token}`}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 px-2 py-1 rounded-md bg-accent text-primary text-[11px] font-medium"
                        >
                          Table QR <ExternalLink className="w-3 h-3" />
                        </a>
                      </td>
                    </tr>
                  ))}
                  {items.length === 0 && <TableEmpty colSpan={7} message="No rooms found" />}
                </tbody>
              </table>
            )}

            {resource === "customers" && (
              <table className="w-full text-xs">
                <thead>
                  <tr>
                    <Th>Host Name</Th>
                    <Th>Company</Th>
                    <Th>Phone</Th>
                    <Th>TIN</Th>
                    <Th align="right">Discount</Th>
                    <Th>Tier</Th>
                    <Th align="right">Statement</Th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {items.map((c) => (
                    <tr key={c.id}>
                      <td className="px-3.5 py-2.5 font-medium text-text">{c.full_name}</td>
                      <td className="px-3.5 py-2.5 text-text-muted">{c.company_name || "—"}</td>
                      <td className="px-3.5 py-2.5 tabular-nums">{c.phone}</td>
                      <td className="px-3.5 py-2.5 font-mono text-text-muted">{c.tax_id || "—"}</td>
                      <td className="px-3.5 py-2.5 text-right tabular-nums">{c.discount_pct}%</td>
                      <td className="px-3.5 py-2.5"><Badge tone={c.is_vip ? "primary" : "neutral"}>{c.is_vip ? "VIP" : "Standard"}</Badge></td>
                      <td className="px-3.5 py-2.5 text-right">
                        <button type="button" onClick={() => openStatement(c.id)} className="px-2 py-1 rounded-md bg-accent text-primary text-[11px] font-medium cursor-pointer">
                          <FileText className="w-3 h-3 inline mr-0.5" />{tr("History")}
                        </button>
                      </td>
                    </tr>
                  ))}
                  {items.length === 0 && <TableEmpty colSpan={7} message="No customers found" />}
                </tbody>
              </table>
            )}

            {resource === "equipment" && (
              <table className="w-full text-xs">
                <thead>
                  <tr>
                    <Th>Code</Th>
                    <Th>Equipment (EN / KH)</Th>
                    <Th>Category</Th>
                    <Th align="right">Pool Qty</Th>
                    <Th align="right">Hourly Fee</Th>
                    <Th>IT Pre-Check</Th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {items.map((e) => (
                    <tr key={e.id}>
                      <td className="px-3.5 py-2.5 font-mono text-primary">{e.code}</td>
                      <td className="px-3.5 py-2.5">
                        <div className="font-medium text-text">{e.name_en}</div>
                        <div className="text-[11px] text-text-muted khmer-safe">{e.name_kh}</div>
                      </td>
                      <td className="px-3.5 py-2.5 capitalize text-text-muted">{e.category.replace("_", " ")}</td>
                      <td className="px-3.5 py-2.5 text-right tabular-nums">{e.total_qty}</td>
                      <td className="px-3.5 py-2.5 text-right tabular-nums">{formatUsd(e.hourly_fee_usd)}</td>
                      <td className="px-3.5 py-2.5"><Badge tone={e.requires_it_check ? "info" : "neutral"}>{e.requires_it_check ? "15-Min Check" : "Standard"}</Badge></td>
                    </tr>
                  ))}
                  {items.length === 0 && <TableEmpty colSpan={6} message="No equipment items" />}
                </tbody>
              </table>
            )}
          </div>
        </Section>

        {/* Room Maintenance Blocks & Pricing Rules */}
        {resource === "rooms" && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <Section title="Scheduled Maintenance Blocks" description="Blocks availability on target room and parent/child halls" flush>
              <table className="w-full text-xs">
                <thead><tr><Th>Room</Th><Th>Window</Th><Th>Status</Th></tr></thead>
                <tbody className="divide-y divide-border">
                  {maintBlocks.map((m) => (
                    <tr key={m.id}>
                      <td className="px-3.5 py-2.5 font-medium">{m.room_name_en}</td>
                      <td className="px-3.5 py-2.5 tabular-nums">{m.start_time.slice(0, 16).replace("T", " ")}</td>
                      <td className="px-3.5 py-2.5"><Badge tone="warning">{tStatus(m.status)}</Badge></td>
                    </tr>
                  ))}
                  {maintBlocks.length === 0 && <TableEmpty colSpan={3} message="No maintenance blocks scheduled" />}
                </tbody>
              </table>
            </Section>

            <Section title="Peak & Weekend Pricing Rules" description="Multipliers applied automatically on backend slot pricing" flush>
              <table className="w-full text-xs">
                <thead><tr><Th>Rule Name</Th><Th>Days</Th><Th align="right">Multiplier</Th></tr></thead>
                <tbody className="divide-y divide-border">
                  {pricingRules.map((p) => (
                    <tr key={p.id}>
                      <td className="px-3.5 py-2.5 font-medium">{p.name}</td>
                      <td className="px-3.5 py-2.5 font-mono text-text-muted">{p.day_of_week_mask}</td>
                      <td className="px-3.5 py-2.5 text-right tabular-nums font-semibold">{p.multiplier}×</td>
                    </tr>
                  ))}
                  {pricingRules.length === 0 && <TableEmpty colSpan={3} message="Standard base rates active (1.0×)" />}
                </tbody>
              </table>
            </Section>
          </div>
        )}

        {/* Equipment Maintenance Logs */}
        {resource === "equipment" && (
          <Section title="Hardware Fault & Maintenance Logs" description="Units under maintenance are excluded from portable rental pools" flush>
            <table className="w-full text-xs">
              <thead><tr><Th>Equipment</Th><Th>Issue</Th><Th align="right">Unavailable Qty</Th><Th>Status</Th><Th align="right">Action</Th></tr></thead>
              <tbody className="divide-y divide-border">
                {eqMaint.map((m) => (
                  <tr key={m.id}>
                    <td className="px-3.5 py-2.5 font-medium">{m.equipment_name}</td>
                    <td className="px-3.5 py-2.5 text-text-muted">{m.issue_description}</td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums">{m.qty_unavailable}</td>
                    <td className="px-3.5 py-2.5"><Badge tone={m.status === "resolved" ? "success" : "warning"}>{tStatus(m.status)}</Badge></td>
                    <td className="px-3.5 py-2.5 text-right">
                      {m.status === "open" && (
                        <button type="button" onClick={() => resolveEqMaint(m.id)} className="px-2 py-1 rounded-md bg-success-soft text-success text-[11px] cursor-pointer">
                          <CheckCircle2 className="w-3 h-3 inline mr-0.5" />{tr("Resolve")}
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
                {eqMaint.length === 0 && <TableEmpty colSpan={5} message="All AV hardware operational" />}
              </tbody>
            </table>
          </Section>
        )}
      </div>

      {/* Customer Statement Modal */}
      <Modal open={Boolean(statement)} onClose={() => setStatement(null)} title={`Customer Statement — ${statement?.customer?.company_name || statement?.customer?.full_name || ""}`}>
        {statement && (
          <div className="space-y-4 text-xs">
            <div className="p-3 rounded-xl bg-card-muted/50 space-y-1">
              <div className="font-semibold text-text">{statement.customer.full_name}</div>
              <div className="text-text-muted">{statement.customer.phone} • TIN: {statement.customer.tax_id || "N/A"}</div>
            </div>
            <div>
              <div className="font-semibold text-text mb-1.5">{tr("Booking History")} ({statement.bookings.length})</div>
              <div className="divide-y divide-border border border-border rounded-xl overflow-hidden">
                {statement.bookings.map((b: any) => (
                  <div key={b.booking_no} className="px-3 py-2 flex items-center justify-between">
                    <div>
                      <span className="font-mono text-primary font-semibold mr-2">{b.booking_no}</span>
                      <span>{b.event_title}</span>
                    </div>
                    <span className="tabular-nums font-semibold">{formatUsd(b.total_usd)}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </Modal>

      <Modal open={open} onClose={() => setOpen(false)} title={`Add ${cfg.title}`}>
        <form onSubmit={handleCreate} className="space-y-3">
          {resource === "customers" ? (
            <>
              <div><FieldLabel>Full Name</FieldLabel><Input required value={form.full_name || ""} onChange={(e) => setForm({ ...form, full_name: e.target.value })} placeholder="Host full name" /></div>
              <div><FieldLabel>Company Name</FieldLabel><Input value={form.company_name || ""} onChange={(e) => setForm({ ...form, company_name: e.target.value })} placeholder="Organization" /></div>
              <div><FieldLabel>Phone</FieldLabel><Input required value={form.phone || ""} onChange={(e) => setForm({ ...form, phone: e.target.value })} placeholder="+855 12 000 000" /></div>
              <div><FieldLabel>Tax ID (TIN)</FieldLabel><Input value={form.tax_id || ""} onChange={(e) => setForm({ ...form, tax_id: e.target.value })} placeholder="K001-..." /></div>
            </>
          ) : (
            <>
              <div><FieldLabel>Code</FieldLabel><Input required value={form.code || ""} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="Unique code" /></div>
              <div><FieldLabel>Name (English)</FieldLabel><Input required value={form.name_en || ""} onChange={(e) => setForm({ ...form, name_en: e.target.value })} placeholder="English name" /></div>
              <div><FieldLabel>Name (Khmer)</FieldLabel><Input value={form.name_kh || ""} onChange={(e) => setForm({ ...form, name_kh: e.target.value })} placeholder="Khmer name" /></div>
              {resource === "rooms" ? (
                <div className="grid grid-cols-2 gap-3">
                  <div><FieldLabel>Capacity</FieldLabel><Input type="number" value={form.capacity || "20"} onChange={(e) => setForm({ ...form, capacity: e.target.value })} /></div>
                  <div><FieldLabel>Half-Day Rate (USD)</FieldLabel><Input type="number" value={form.half_day_rate_usd || "150"} onChange={(e) => setForm({ ...form, half_day_rate_usd: e.target.value })} /></div>
                </div>
              ) : (
                <div className="grid grid-cols-2 gap-3">
                  <div><FieldLabel>Pool Quantity</FieldLabel><Input type="number" value={form.total_qty || "2"} onChange={(e) => setForm({ ...form, total_qty: e.target.value })} /></div>
                  <div><FieldLabel>Hourly Fee (USD)</FieldLabel><Input type="number" value={form.hourly_fee_usd || "10"} onChange={(e) => setForm({ ...form, hourly_fee_usd: e.target.value })} /></div>
                </div>
              )}
            </>
          )}
          <div className="pt-2 flex justify-end gap-2">
            <button type="button" onClick={() => setOpen(false)} className="h-9 px-3 rounded-lg border border-border text-xs cursor-pointer">{tr("Cancel")}</button>
            <button type="submit" className="h-9 px-4 rounded-lg bg-primary text-primary-fg text-xs font-semibold cursor-pointer">{tr("Save")}</button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
