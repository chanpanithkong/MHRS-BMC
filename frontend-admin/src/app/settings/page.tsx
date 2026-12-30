"use client";

import React, { useEffect, useState } from "react";
import { Building2, CalendarOff, Database, FileClock, MessageSquare, RefreshCw, Settings, Shield, Users, Wifi } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { RbacMatrixPanel } from "@/components/settings/rbac-matrix-panel";
import { Badge, FieldLabel, Input, Modal, PageHeader, Section, StatCard, TableEmpty, Th } from "@/components/ui";
import { apiFetch } from "@/lib/api";
import { tr } from "@/lib/i18n";

const TABS = [
  { id: "branches", label: "Branches & Holidays", icon: Building2 },
  { id: "users", label: "Users & Accounts", icon: Users },
  { id: "rbac", label: "RBAC Matrix", icon: Shield },
  { id: "telegram", label: "Telegram & Templates", icon: MessageSquare },
  { id: "system", label: "System & Backup", icon: Database },
  { id: "audit", label: "Audit Trail", icon: FileClock },
] as const;

export default function SettingsPage() {
  const [tab, setTab] = useState<(typeof TABS)[number]["id"]>("rbac");
  const [branches, setBranches] = useState<any[]>([]);
  const [holidays, setHolidays] = useState<any[]>([]);
  const [users, setUsers] = useState<any[]>([]);
  const [templates, setTemplates] = useState<any[]>([]);
  const [deliveries, setDeliveries] = useState<any[]>([]);
  const [arqJobs, setArqJobs] = useState<any[]>([]);
  const [health, setHealth] = useState<any>(null);
  const [sysCfg, setSysCfg] = useState<any>(null);
  const [audit, setAudit] = useState<any[]>([]);
  const [wifiBranch, setWifiBranch] = useState<any>(null);
  const [wifiForm, setWifiForm] = useState({ new_ssid: "", new_password: "", reason: "Scheduled security rotation" });
  const [notice, setNotice] = useState("");

  const load = () => {
    apiFetch<{ items: any[] }>("/branches").then((r) => setBranches(r.items || [])).catch(() => {});
    apiFetch<{ items: any[] }>("/branches/holidays").then((r) => setHolidays(r.items || [])).catch(() => {});
    apiFetch<{ items: any[] }>("/iam/users").then((r) => setUsers(r.items || [])).catch(() => {});
    apiFetch<{ items: any[] }>("/telegram/templates").then((r) => setTemplates(r.items || [])).catch(() => {});
    apiFetch<{ items: any[] }>("/telegram/deliveries").then((r) => setDeliveries(r.items || [])).catch(() => {});
    apiFetch<{ items: any[] }>("/system/arq-jobs").then((r) => setArqJobs(r.items || [])).catch(() => {});
    apiFetch("/system/health").then(setHealth).catch(() => {});
    apiFetch("/system/settings").then(setSysCfg).catch(() => {});
    apiFetch<{ items: any[] }>("/iam/audit-logs").then((r) => setAudit(r.items || [])).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const rotateWifi = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!wifiBranch) return;
    await apiFetch(`/branches/${wifiBranch.id}/rotate-wifi`, { method: "POST", body: JSON.stringify(wifiForm) });
    setWifiBranch(null);
    setNotice("Guest Wi-Fi credentials rotated and QR payloads updated");
    load();
  };

  const retryDelivery = async (id: string) => {
    await apiFetch(`/telegram/deliveries/${id}/retry`, { method: "POST" });
    setNotice("Notification delivery retried");
    load();
  };

  const rawBackup = String(health?.integrations?.PG_BACKUP || "standby");
  const backupStatus = rawBackup.startsWith("ok") ? "Healthy" : "Standby";
  const backupSub = rawBackup.includes("(") ? rawBackup.slice(rawBackup.indexOf("(") + 1, rawBackup.indexOf(")")) : "14-day retention";

  return (
    <AppShell>
      <PageHeader
        icon={Settings}
        title="System Settings & Governance"
        subtitle="Branches, holidays, dual-currency rates, staff RBAC matrix, Telegram templates and backups"
      />

      {notice && <div className="mb-4 p-3 rounded-xl border border-success/25 bg-success-soft text-success text-xs">{notice}</div>}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-5">
        <StatCard label="Active Branches" value={branches.length} icon={Building2} accent="primary" />
        <StatCard label="Staff Accounts" value={users.length} icon={Users} accent="info" />
        <StatCard label="KHQR Mode" value={(health?.integrations?.KHQR_ADAPTER || "sandbox").toUpperCase()} icon={Database} accent="success" />
        <StatCard label="Backup Sidecar" value={backupStatus} subvalue={backupSub} icon={Shield} accent="warning" />
      </div>

      <div className="flex flex-wrap gap-2 mb-5">
        {TABS.map((t) => {
          const Icon = t.icon;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id)}
              className={`h-9 px-3.5 rounded-xl border text-xs font-medium flex items-center gap-2 cursor-pointer khmer-safe ${
                tab === t.id ? "border-primary bg-accent text-primary" : "border-border bg-card text-text-muted hover:text-text"
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              {tr(t.label)}
            </button>
          );
        })}
      </div>

      {tab === "rbac" && (
        <Section title="Role & Permission Matrix" description="Compare, edit and audit permissions across all 6 staff roles">
          <RbacMatrixPanel />
        </Section>
      )}

      {tab === "branches" && (
        <div className="space-y-5">
          <Section title="Venue Branches & Guest Wi-Fi" description="Single-brand multi-branch configuration and exchange rate overrides" flush>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr>
                    <Th>Code</Th>
                    <Th>Branch Name</Th>
                    <Th>Guest Wi-Fi SSID</Th>
                    <Th align="right">KHR Rate</Th>
                    <Th>Hours</Th>
                    <Th align="right">Actions</Th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {branches.map((b) => (
                    <tr key={b.id}>
                      <td className="px-3.5 py-2.5 font-mono text-primary font-semibold">{b.code}</td>
                      <td className="px-3.5 py-2.5">
                        <div className="font-medium text-text">{b.name_en}</div>
                        <div className="text-[11px] text-text-muted khmer-safe">{b.name_kh}</div>
                      </td>
                      <td className="px-3.5 py-2.5 font-mono text-text-muted"><Wifi className="w-3.5 h-3.5 inline mr-1 text-primary" />{b.wifi_ssid}</td>
                      <td className="px-3.5 py-2.5 text-right tabular-nums">{(b.exchange_rate_override || 4100).toLocaleString()} ៛</td>
                      <td className="px-3.5 py-2.5 tabular-nums">{b.open_time} – {b.close_time}</td>
                      <td className="px-3.5 py-2.5 text-right">
                        <button
                          type="button"
                          onClick={() => { setWifiBranch(b); setWifiForm({ new_ssid: b.wifi_ssid, new_password: "", reason: "Scheduled rotation" }); }}
                          className="px-2 py-1 rounded-md bg-accent text-primary text-[11px] font-medium cursor-pointer"
                        >
                          {tr("Rotate Wi-Fi")}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Section>

          <Section title="Cambodian Holidays & Blackout Dates" description="Closed holidays automatically block new bookings" flush>
            <table className="w-full text-xs">
              <thead><tr><Th>Date</Th><Th>Holiday (EN / KH)</Th><Th>Booking Guard</Th></tr></thead>
              <tbody className="divide-y divide-border">
                {holidays.map((h) => (
                  <tr key={h.id}>
                    <td className="px-3.5 py-2.5 font-mono">{h.holiday_date}</td>
                    <td className="px-3.5 py-2.5">
                      <div className="font-medium text-text">{h.name_en}</div>
                      <div className="text-[11px] text-text-muted khmer-safe">{h.name_kh}</div>
                    </td>
                    <td className="px-3.5 py-2.5"><Badge tone={h.is_closed ? "danger" : "info"}><CalendarOff className="w-3 h-3 inline mr-1" />{h.is_closed ? "Closed" : "Open"}</Badge></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Section>
        </div>
      )}

      {tab === "users" && (
        <Section title="Staff Directory" description="Role-scoped accounts with MFA status" flush>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr>
                  <Th>Full Name</Th>
                  <Th>Email</Th>
                  <Th>Role</Th>
                  <Th>Branch Scope</Th>
                  <Th>2FA</Th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="px-3.5 py-2.5 font-medium text-text">{u.full_name}</td>
                    <td className="px-3.5 py-2.5 text-text-muted">{u.email}</td>
                    <td className="px-3.5 py-2.5"><Badge tone="primary">{u.role_code}</Badge></td>
                    <td className="px-3.5 py-2.5 font-mono">{u.branch_code}</td>
                    <td className="px-3.5 py-2.5"><Badge tone={u.mfa_enabled ? "success" : "neutral"}>{u.mfa_enabled ? "Enabled" : "Off"}</Badge></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Section>
      )}

      {tab === "telegram" && (
        <div className="space-y-5">
          <Section title="Bilingual Notification Templates" description="EN & KH templates for booking confirmations, ghost-release and pantry/IT alerts" flush>
            <table className="w-full text-xs">
              <thead><tr><Th>Code</Th><Th>Channel</Th><Th>English Body</Th><Th>Khmer Body</Th></tr></thead>
              <tbody className="divide-y divide-border">
                {templates.map((t) => (
                  <tr key={t.id}>
                    <td className="px-3.5 py-2.5 font-mono text-primary font-semibold">{t.code}</td>
                    <td className="px-3.5 py-2.5 capitalize">{t.channel}</td>
                    <td className="px-3.5 py-2.5 text-text-muted">{t.body_en}</td>
                    <td className="px-3.5 py-2.5 text-text-muted khmer-safe">{t.body_kh}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Section>

          <Section title="Outbound Telegram Delivery Log" description="Retry failed deliveries with exponential backoff tracking" flush>
            <table className="w-full text-xs">
              <thead><tr><Th>Template</Th><Th>Target</Th><Th>Message</Th><Th>Status</Th><Th align="right">Action</Th></tr></thead>
              <tbody className="divide-y divide-border">
                {deliveries.slice(0, 15).map((d) => (
                  <tr key={d.id}>
                    <td className="px-3.5 py-2.5 font-mono text-primary">{d.template_code || "ALERT"}</td>
                    <td className="px-3.5 py-2.5 font-mono text-text-muted">{d.target}</td>
                    <td className="px-3.5 py-2.5 text-text-muted max-w-xs truncate">{d.payload_text}</td>
                    <td className="px-3.5 py-2.5"><Badge tone={d.status === "sent" ? "success" : "danger"}>{d.status}</Badge></td>
                    <td className="px-3.5 py-2.5 text-right">
                      <button type="button" onClick={() => retryDelivery(d.id)} className="px-2 py-0.5 rounded border border-border text-[11px] cursor-pointer">
                        <RefreshCw className="w-3 h-3 inline mr-0.5" />{tr("Retry")}
                      </button>
                    </td>
                  </tr>
                ))}
                {deliveries.length === 0 && <TableEmpty colSpan={5} message="No outbound deliveries yet" />}
              </tbody>
            </table>
          </Section>
        </div>
      )}

      {tab === "system" && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <Section title="System Configuration & Secrets" description="Secrets are encrypted and masked in API responses" flush>
              <table className="w-full text-xs">
                <thead><tr><Th>Key</Th><Th>Value</Th></tr></thead>
                <tbody className="divide-y divide-border">
                  {(sysCfg?.settings || []).map((s: any) => (
                    <tr key={s.key}>
                      <td className="px-3.5 py-2.5 font-mono text-primary">{s.key}</td>
                      <td className="px-3.5 py-2.5 font-mono text-text-muted">{s.value}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Section>

            <Section title="Integrations & Document Sequences" description="Live infrastructure status and yearly numbering counters">
              <div className="space-y-2">
                {Object.entries(health?.integrations || {}).map(([k, v]) => (
                  <div key={k} className="flex items-center justify-between py-1.5 border-b border-border/60 text-xs">
                    <span className="font-mono text-text-muted">{k}</span>
                    <Badge tone="success">{String(v)}</Badge>
                  </div>
                ))}
              </div>
            </Section>
          </div>

          <Section title="Background Worker Job Runs" description="1-min ghost-release, 30-min pantry alerts and 15-min IT check executions" flush>
            <table className="w-full text-xs">
              <thead><tr><Th>Job Name</Th><Th>Status</Th><Th align="right">Affected</Th><Th>Detail</Th><Th>Started</Th></tr></thead>
              <tbody className="divide-y divide-border">
                {arqJobs.slice(0, 15).map((j) => (
                  <tr key={j.id}>
                    <td className="px-3.5 py-2.5 font-mono text-primary">{j.job_name}</td>
                    <td className="px-3.5 py-2.5"><Badge tone="success">{j.status}</Badge></td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums">{j.affected_count}</td>
                    <td className="px-3.5 py-2.5 text-text-muted">{j.detail}</td>
                    <td className="px-3.5 py-2.5 tabular-nums">{j.started_at.replace("T", " ").slice(0, 19)}</td>
                  </tr>
                ))}
                {arqJobs.length === 0 && <TableEmpty colSpan={5} message="Worker sweeps running every 60 seconds" />}
              </tbody>
            </table>
          </Section>
        </div>
      )}

      {tab === "audit" && (
        <Section title="Immutable Audit Trail" description="Append-only security and operational event log" flush>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr>
                  <Th>Timestamp</Th>
                  <Th>Actor</Th>
                  <Th>Action</Th>
                  <Th>Entity</Th>
                  <Th>Correlation ID</Th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {audit.map((l) => (
                  <tr key={l.id}>
                    <td className="px-3.5 py-2.5 tabular-nums whitespace-nowrap">{l.created_at.replace("T", " ").slice(0, 19)}</td>
                    <td className="px-3.5 py-2.5 text-text">{l.actor_email}</td>
                    <td className="px-3.5 py-2.5 font-mono text-primary">{l.action}</td>
                    <td className="px-3.5 py-2.5 text-text-muted">{l.entity_type}</td>
                    <td className="px-3.5 py-2.5 font-mono text-text-muted">{l.correlation_id}</td>
                  </tr>
                ))}
                {audit.length === 0 && <TableEmpty colSpan={5} message="No audit events yet" />}
              </tbody>
            </table>
          </div>
        </Section>
      )}

      <Modal open={Boolean(wifiBranch)} onClose={() => setWifiBranch(null)} title={`Rotate Guest Wi-Fi (${wifiBranch?.code || ""})`}>
        <form onSubmit={rotateWifi} className="space-y-3">
          <div><FieldLabel>New Wi-Fi SSID</FieldLabel><Input required value={wifiForm.new_ssid} onChange={(e) => setWifiForm({ ...wifiForm, new_ssid: e.target.value })} /></div>
          <div><FieldLabel>New Wi-Fi Password</FieldLabel><Input required value={wifiForm.new_password} onChange={(e) => setWifiForm({ ...wifiForm, new_password: e.target.value })} placeholder="Strong guest password" /></div>
          <div><FieldLabel>Reason</FieldLabel><Input value={wifiForm.reason} onChange={(e) => setWifiForm({ ...wifiForm, reason: e.target.value })} /></div>
          <div className="pt-2 flex justify-end gap-2">
            <button type="button" onClick={() => setWifiBranch(null)} className="h-9 px-3 rounded-lg border border-border text-xs cursor-pointer">{tr("Cancel")}</button>
            <button type="submit" className="h-9 px-4 rounded-lg bg-primary text-primary-fg text-xs font-semibold cursor-pointer">{tr("Rotate & Update QRs")}</button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
