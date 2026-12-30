"use client";

import React, { useEffect, useState } from "react";
import { KeyRound, ShieldCheck, Trash2, UserCircle } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { useAuth } from "@/components/auth-provider";
import { Badge, FieldLabel, Input, PageHeader, Section, TableEmpty, Th } from "@/components/ui";
import { apiFetch } from "@/lib/api";
import { tr } from "@/lib/i18n";

export default function AccountPage() {
  const { user, refreshUser } = useAuth();
  const [sessions, setSessions] = useState<any[]>([]);
  const [history, setHistory] = useState<any[]>([]);
  const [pwForm, setPwForm] = useState({ current_password: "", new_password: "" });
  const [totpSecret, setTotpSecret] = useState("");
  const [totpCode, setTotpCode] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = async () => {
    const res = await apiFetch<{ sessions: any[]; login_history: any[] }>("/auth/sessions");
    setSessions(res.sessions || []);
    setHistory(res.login_history || []);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const changePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await apiFetch("/auth/change-password", { method: "POST", body: JSON.stringify(pwForm) });
      setPwForm({ current_password: "", new_password: "" });
      setMsg("Password updated successfully");
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const startMfa = async () => {
    const res = await apiFetch<{ secret: string }>("/auth/mfa/setup", { method: "POST" });
    setTotpSecret(res.secret);
  };

  const enableMfa = async () => {
    setErr("");
    try {
      await apiFetch("/auth/mfa/enable", { method: "POST", body: JSON.stringify({ code: totpCode }) });
      setTotpSecret("");
      setTotpCode("");
      await refreshUser();
      setMsg("Two-Factor Authentication enabled");
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const revokeSession = async (id: string) => {
    await apiFetch(`/auth/sessions/${id}`, { method: "DELETE" });
    await load();
  };

  return (
    <AppShell>
      <PageHeader
        icon={UserCircle}
        title="My Account & Security"
        subtitle="Manage password, TOTP 2FA authenticator, active sessions and login audit history"
      />

      {msg && <div className="mb-4 p-3 rounded-xl border border-success/25 bg-success-soft text-success text-xs">{msg}</div>}
      {err && <div className="mb-4 p-3 rounded-xl border border-danger/25 bg-danger-soft text-danger text-xs">{err}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mb-5">
        <Section title="Change Password" description="Minimum 8 characters; hashed with Argon2id">
          <form onSubmit={changePassword} className="space-y-3">
            <div>
              <FieldLabel>Current Password</FieldLabel>
              <Input type="password" required value={pwForm.current_password} onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })} placeholder="Current password" />
            </div>
            <div>
              <FieldLabel>New Password</FieldLabel>
              <Input type="password" required minLength={8} value={pwForm.new_password} onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })} placeholder="New strong password" />
            </div>
            <button type="submit" className="h-9 px-4 rounded-xl bg-primary text-primary-fg text-xs font-semibold flex items-center gap-1.5 cursor-pointer">
              <KeyRound className="w-3.5 h-3.5" />
              {tr("Update Password")}
            </button>
          </form>
        </Section>

        <Section title="Two-Factor Authentication (TOTP)" description="Protect privileged staff accounts with Google Authenticator or Authy">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs text-text-muted">{tr("Status")}</span>
              <Badge tone={user?.mfa_enabled ? "success" : "warning"} dot>
                {user?.mfa_enabled ? "2FA Enabled" : "Not Enabled"}
              </Badge>
            </div>
            {!user?.mfa_enabled && !totpSecret && (
              <button type="button" onClick={startMfa} className="h-9 px-4 rounded-xl bg-primary text-primary-fg text-xs font-semibold flex items-center gap-1.5 cursor-pointer">
                <ShieldCheck className="w-3.5 h-3.5" />
                {tr("Configure Authenticator")}
              </button>
            )}
            {totpSecret && (
              <div className="space-y-2.5 p-3 rounded-xl border border-border bg-card-muted/40">
                <div className="text-xs text-text-muted">Secret Key: <span className="font-mono font-bold text-text">{totpSecret}</span></div>
                <Input value={totpCode} onChange={(e) => setTotpCode(e.target.value)} placeholder="Enter 6-digit code" maxLength={6} />
                <button type="button" onClick={enableMfa} className="h-8 px-3 rounded-lg bg-success text-white text-xs font-semibold cursor-pointer">
                  {tr("Verify & Enable 2FA")}
                </button>
              </div>
            )}
          </div>
        </Section>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <Section title="Active Sessions" description="Revoke compromised or stale browser sessions" flush>
          <table className="w-full text-xs">
            <thead><tr><Th>IP Address</Th><Th>Created</Th><Th>State</Th><Th align="right">Action</Th></tr></thead>
            <tbody className="divide-y divide-border">
              {sessions.map((s) => (
                <tr key={s.id}>
                  <td className="px-3.5 py-2.5 font-mono">{s.ip_address || "local"}</td>
                  <td className="px-3.5 py-2.5 tabular-nums">{s.created_at.replace("T", " ").slice(0, 16)}</td>
                  <td className="px-3.5 py-2.5"><Badge tone={s.revoked_at ? "danger" : "success"}>{s.is_current ? "Current" : s.revoked_at ? "Revoked" : "Active"}</Badge></td>
                  <td className="px-3.5 py-2.5 text-right">
                    {!s.revoked_at && !s.is_current && (
                      <button type="button" onClick={() => revokeSession(s.id)} className="text-danger hover:underline cursor-pointer">
                        <Trash2 className="w-3.5 h-3.5 inline" />
                      </button>
                    )}
                  </td>
                </tr>
              ))}
              {sessions.length === 0 && <TableEmpty colSpan={4} message="No sessions" />}
            </tbody>
          </table>
        </Section>

        <Section title="Login History" description="Recent authentication audit events" flush>
          <table className="w-full text-xs">
            <thead><tr><Th>Event</Th><Th>IP Address</Th><Th>Timestamp</Th></tr></thead>
            <tbody className="divide-y divide-border">
              {history.map((h) => (
                <tr key={h.id}>
                  <td className="px-3.5 py-2.5 font-mono text-primary">{h.action}</td>
                  <td className="px-3.5 py-2.5 font-mono text-text-muted">{h.ip_address || "local"}</td>
                  <td className="px-3.5 py-2.5 tabular-nums">{h.created_at.replace("T", " ").slice(0, 19)}</td>
                </tr>
              ))}
              {history.length === 0 && <TableEmpty colSpan={3} message="No login events" />}
            </tbody>
          </table>
        </Section>
      </div>
    </AppShell>
  );
}
