"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, Headphones, ShieldAlert, Wrench } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Badge, PageHeader, Section, TableEmpty, Th } from "@/components/ui";
import { apiFetch } from "@/lib/api";
import { tr, tStatus } from "@/lib/i18n";

export default function SupportPage() {
  const [tickets, setTickets] = useState<any[]>([]);
  const [checklists, setChecklists] = useState<any[]>([]);
  const [slaPolicies, setSlaPolicies] = useState<any[]>([]);
  const [notice, setNotice] = useState("");

  const load = async () => {
    const [tRes, cRes, sRes] = await Promise.all([
      apiFetch<{ items: any[] }>("/support/tickets"),
      apiFetch<{ items: any[] }>("/equipment/checklists"),
      apiFetch<{ items: any[] }>("/support/sla-policies"),
    ]);
    setTickets(tRes.items || []);
    setChecklists(cRes.items || []);
    setSlaPolicies(sRes.items || []);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const actTicket = async (id: string, action: "acknowledge" | "resolve") => {
    await apiFetch(`/support/tickets/${id}/action`, {
      method: "POST",
      body: JSON.stringify({ action }),
    });
    await load();
  };

  const verifyChecklist = async (id: string) => {
    await apiFetch(`/equipment/checklists/${id}/verify?status=verified`, { method: "POST" });
    await load();
  };

  const runSweep = async () => {
    const res = await apiFetch<{ affected: number }>("/support/sla-sweep", { method: "POST" });
    setNotice(`IT pre-check & SLA monitor processed ${res.affected} item(s)`);
    await load();
  };

  return (
    <AppShell>
      <PageHeader
        icon={Headphones}
        title="IT Support & AV Checklists"
        subtitle="1-tap Table QR support tickets synced with Telegram inline buttons and 15-min AV checks"
        action={
          <button
            type="button"
            onClick={runSweep}
            className="h-9 px-3 rounded-xl bg-primary text-primary-fg text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            <ShieldAlert className="w-3.5 h-3.5" />
            {tr("Run IT & SLA Sweep")}
          </button>
        }
      />

      {notice && <div className="mb-4 p-3 rounded-xl border border-info/25 bg-info-soft text-info text-xs">{notice}</div>}

      <div className="space-y-5">
        <Section title="Live Support Ticket Board" description="Acknowledge or resolve in-room technical and facility issues" flush>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr>
                  <Th>Ticket No</Th>
                  <Th>Room</Th>
                  <Th>Issue Type</Th>
                  <Th>Description</Th>
                  <Th>SLA</Th>
                  <Th>Status</Th>
                  <Th align="right">Actions</Th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {tickets.map((t) => (
                  <tr key={t.id} className="hover:bg-card-muted/40">
                    <td className="px-3.5 py-2.5 font-mono font-semibold text-primary">{t.ticket_no}</td>
                    <td className="px-3.5 py-2.5 font-medium text-text">{t.room_name_en}</td>
                    <td className="px-3.5 py-2.5 capitalize">{t.issue_type.replace("_", " ")}</td>
                    <td className="px-3.5 py-2.5 text-text-muted">{t.description}</td>
                    <td className="px-3.5 py-2.5">
                      <Badge tone={t.sla_breached ? "danger" : "success"}>
                        {t.sla_breached ? "Escalated" : "Within SLA"}
                      </Badge>
                    </td>
                    <td className="px-3.5 py-2.5">
                      <Badge tone={t.status === "resolved" ? "success" : t.status === "in_progress" ? "info" : "warning"} dot>
                        {tStatus(t.status)}
                      </Badge>
                    </td>
                    <td className="px-3.5 py-2.5 text-right whitespace-nowrap space-x-1">
                      {t.status === "open" && (
                        <button type="button" onClick={() => actTicket(t.id, "acknowledge")} className="px-2.5 py-1 rounded-md bg-info-soft text-info text-[11px] font-medium cursor-pointer">
                          {tr("Acknowledge")}
                        </button>
                      )}
                      {t.status !== "resolved" && (
                        <button type="button" onClick={() => actTicket(t.id, "resolve")} className="px-2.5 py-1 rounded-md bg-success-soft text-success text-[11px] font-medium cursor-pointer">
                          <CheckCircle2 className="w-3 h-3 inline mr-0.5" />
                          {tr("Resolve")}
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
                {tickets.length === 0 && <TableEmpty colSpan={7} message="No support tickets" />}
              </tbody>
            </table>
          </div>
        </Section>

        <Section title="15-Minute Pre-Meeting AV Checklists" description="Automatic hardware readiness checks before meetings with AV add-ons" flush>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr>
                  <Th>Booking No</Th>
                  <Th>Room</Th>
                  <Th>Scheduled Check</Th>
                  <Th>Notes</Th>
                  <Th>Status</Th>
                  <Th align="right">Action</Th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {checklists.map((c) => (
                  <tr key={c.id}>
                    <td className="px-3.5 py-2.5 font-mono font-medium text-primary">{c.booking_no}</td>
                    <td className="px-3.5 py-2.5">{c.room_name_en}</td>
                    <td className="px-3.5 py-2.5 tabular-nums">{c.scheduled_check_at.replace("T", " ").slice(0, 16)}</td>
                    <td className="px-3.5 py-2.5 text-text-muted">{c.notes}</td>
                    <td className="px-3.5 py-2.5"><Badge tone={c.status === "verified" ? "success" : "warning"}>{tStatus(c.status)}</Badge></td>
                    <td className="px-3.5 py-2.5 text-right">
                      {c.status !== "verified" && (
                        <button type="button" onClick={() => verifyChecklist(c.id)} className="px-2.5 py-1 rounded-md bg-success-soft text-success text-[11px] font-medium cursor-pointer">
                          <Wrench className="w-3 h-3 inline mr-0.5" />
                          {tr("Verify Ready")}
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
                {checklists.length === 0 && <TableEmpty colSpan={6} message="No pending AV checklists" />}
              </tbody>
            </table>
          </div>
        </Section>

        <Section title="Support SLA Policies" description="Configurable acknowledge, resolve and manager escalation targets per ticket type" flush>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr>
                  <Th>Issue Type</Th>
                  <Th align="right">Ack Target (Mins)</Th>
                  <Th align="right">Resolve Target (Mins)</Th>
                  <Th align="right">Escalate After (Mins)</Th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {slaPolicies.map((p) => (
                  <tr key={p.id}>
                    <td className="px-3.5 py-2.5 font-medium capitalize text-text">{p.issue_type.replace("_", " ")}</td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums">{p.acknowledge_target_mins}m</td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums">{p.resolve_target_mins}m</td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums text-warning font-medium">{p.escalate_to_manager_mins}m</td>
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
