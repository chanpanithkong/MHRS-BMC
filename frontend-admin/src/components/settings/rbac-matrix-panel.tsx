"use client";

import React, { useEffect, useState } from "react";
import { Shield, Check, Save } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { Badge, Tooltip } from "@/components/ui";
import { tr } from "@/lib/i18n";

interface RbacData {
  modules: { code: string; name: string; domain: string }[];
  actions: string[];
  roles: { code: string; name: string; description: string; is_system: boolean }[];
  matrix: Record<string, Record<string, Record<string, boolean>>>;
}

function getTier(flags?: Record<string, boolean>): { code: string; tone: "primary" | "success" | "warning" | "info" | "neutral"; label: string } {
  if (!flags) return { code: "—", tone: "neutral", label: "No access" };
  const enabled = Object.entries(flags).filter(([, v]) => v).map(([k]) => k);
  if (enabled.length === 0) return { code: "—", tone: "neutral", label: "No access" };
  if (enabled.length >= 7) return { code: "M", tone: "primary", label: `Manage (${enabled.join(", ")})` };
  if (enabled.includes("approve") || enabled.includes("cancel")) return { code: "A", tone: "warning", label: `Approve (${enabled.join(", ")})` };
  if (enabled.includes("create") || enabled.includes("update") || enabled.includes("process")) return { code: "W", tone: "success", label: `Write (${enabled.join(", ")})` };
  return { code: "V", tone: "info", label: `View (${enabled.join(", ")})` };
}

export function RbacMatrixPanel() {
  const [data, setData] = useState<RbacData | null>(null);
  const [view, setView] = useState<"grid" | "editor" | "directory">("grid");
  const [selectedRole, setSelectedRole] = useState("branch_manager");
  const [draft, setDraft] = useState<Record<string, Record<string, boolean>>>({});
  const [dirty, setDirty] = useState(false);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");

  const load = async () => {
    const res = await apiFetch<RbacData>("/iam/rbac/matrix");
    setData(res);
    setDraft(JSON.parse(JSON.stringify(res.matrix[selectedRole] || {})));
    setDirty(false);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  useEffect(() => {
    if (data) {
      setDraft(JSON.parse(JSON.stringify(data.matrix[selectedRole] || {})));
      setDirty(false);
    }
  }, [selectedRole, data]);

  if (!data) return <div className="h-48 rounded-xl skeleton-shimmer" />;

  const toggleFlag = (mod: string, act: string) => {
    if (selectedRole === "hq_admin") return;
    setDraft((prev) => ({
      ...prev,
      [mod]: { ...(prev[mod] || {}), [act]: !prev[mod]?.[act] },
    }));
    setDirty(true);
  };

  const applyPreset = (mod: string, preset: "none" | "view" | "edit" | "full") => {
    if (selectedRole === "hq_admin") return;
    const next: Record<string, boolean> = {};
    for (const a of data.actions) {
      if (preset === "none") next[a] = false;
      else if (preset === "view") next[a] = a === "view";
      else if (preset === "edit") next[a] = ["view", "create", "update", "process"].includes(a);
      else next[a] = true;
    }
    setDraft((prev) => ({ ...prev, [mod]: next }));
    setDirty(true);
  };

  const saveRole = async () => {
    setSaving(true);
    setMsg("");
    try {
      await apiFetch("/iam/rbac/matrix", {
        method: "PUT",
        body: JSON.stringify({ role_code: selectedRole, permissions: draft }),
      });
      await load();
      setMsg("Permissions saved");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="inline-flex rounded-xl border border-border bg-card-muted p-1">
          {(["grid", "editor", "directory"] as const).map((v) => (
            <button
              key={v}
              type="button"
              onClick={() => setView(v)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium cursor-pointer khmer-safe ${
                view === v ? "bg-card text-text shadow-xs" : "text-text-muted hover:text-text"
              }`}
            >
              {v === "grid" ? tr("Cross-Role Grid") : v === "editor" ? tr("Role Editor") : tr("Directory")}
            </button>
          ))}
        </div>
        {msg && <Badge tone="success" dot>{msg}</Badge>}
      </div>

      {/* View 1: Cross-Role Comparison Grid */}
      {view === "grid" && (
        <div className="overflow-x-auto rounded-xl border border-border">
          <table className="w-full text-xs">
            <thead>
              <tr className="bg-card-muted/60 border-b border-border">
                <th className="sticky left-0 bg-card-muted px-3 py-2.5 text-left font-semibold text-text-muted">{tr("Module")}</th>
                {data.roles.map((r) => (
                  <th key={r.code} className="px-3 py-2.5 text-center font-semibold text-text-muted whitespace-nowrap">
                    {r.name}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {data.modules.map((m) => (
                <tr key={m.code} className="hover:bg-card-muted/40">
                  <td className="sticky left-0 bg-card px-3 py-2 font-medium text-text whitespace-nowrap">
                    <div>{tr(m.name)}</div>
                    <div className="text-[10px] text-text-muted">{tr(m.domain)}</div>
                  </td>
                  {data.roles.map((r) => {
                    const tier = getTier(data.matrix[r.code]?.[m.code]);
                    return (
                      <td key={r.code} className="px-3 py-2 text-center">
                        <Tooltip content={tier.label}>
                          <Badge tone={tier.tone}>{tier.code}</Badge>
                        </Tooltip>
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* View 2: Inline 2-Pane Role Editor */}
      {view === "editor" && (
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
          <div className="space-y-1.5">
            {data.roles.map((r) => {
              const totalSlots = data.modules.length * data.actions.length;
              let granted = 0;
              Object.values(data.matrix[r.code] || {}).forEach((flags) =>
                Object.values(flags).forEach((v) => { if (v) granted++; })
              );
              const pct = Math.round((granted / Math.max(1, totalSlots)) * 100);
              return (
                <button
                  key={r.code}
                  type="button"
                  onClick={() => setSelectedRole(r.code)}
                  className={`w-full p-3 rounded-xl border text-left transition-colors cursor-pointer ${
                    selectedRole === r.code ? "border-primary bg-accent/50" : "border-border bg-card hover:bg-card-muted"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-text">{r.name}</span>
                    <span className="text-[11px] font-mono text-text-muted">{pct}%</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-card-muted mt-2 overflow-hidden">
                    <div className="h-full bg-primary rounded-full" style={{ width: `${pct}%` }} />
                  </div>
                </button>
              );
            })}
          </div>

          <div className="lg:col-span-3 rounded-xl border border-border overflow-hidden">
            <div className="px-4 py-2.5 bg-card-muted/60 border-b border-border flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Shield className="w-4 h-4 text-primary" />
                <span className="text-xs font-semibold text-text">
                  {data.roles.find((r) => r.code === selectedRole)?.name}
                </span>
              </div>
              <button
                type="button"
                disabled={!dirty || saving || selectedRole === "hq_admin"}
                onClick={saveRole}
                className="h-8 px-3 rounded-lg bg-primary text-primary-fg text-xs font-medium flex items-center gap-1.5 disabled:opacity-40 cursor-pointer"
              >
                <Save className="w-3.5 h-3.5" />
                {saving ? tr("Saving...") : tr("Save Changes")}
              </button>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-border text-text-muted">
                    <th className="px-3 py-2 text-left">{tr("Module")}</th>
                    <th className="px-3 py-2 text-left">{tr("Capabilities")}</th>
                    <th className="px-3 py-2 text-right">{tr("Presets")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {data.modules.map((m) => (
                    <tr key={m.code}>
                      <td className="px-3 py-2 font-medium text-text whitespace-nowrap">{tr(m.name)}</td>
                      <td className="px-3 py-2">
                        <div className="flex flex-wrap gap-1">
                          {data.actions.map((act) => {
                            const on = Boolean(draft[m.code]?.[act]);
                            return (
                              <button
                                key={act}
                                type="button"
                                disabled={selectedRole === "hq_admin"}
                                onClick={() => toggleFlag(m.code, act)}
                                className={`px-2 py-0.5 rounded-md border text-[11px] capitalize cursor-pointer ${
                                  on
                                    ? "border-primary/40 bg-accent text-primary font-semibold"
                                    : "border-border bg-card text-text-muted"
                                }`}
                              >
                                {on && <Check className="w-2.5 h-2.5 inline mr-0.5" />}
                                {act}
                              </button>
                            );
                          })}
                        </div>
                      </td>
                      <td className="px-3 py-2 text-right whitespace-nowrap">
                        <div className="inline-flex gap-1">
                          {(["none", "view", "edit", "full"] as const).map((p) => (
                            <button
                              key={p}
                              type="button"
                              disabled={selectedRole === "hq_admin"}
                              onClick={() => applyPreset(m.code, p)}
                              className="px-1.5 py-0.5 rounded border border-border hover:bg-card-muted text-[10px] text-text-muted cursor-pointer"
                            >
                              {p}
                            </button>
                          ))}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* View 3: Role Directory with Coverage Bars */}
      {view === "directory" && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {data.roles.map((r) => {
            const totalSlots = data.modules.length * data.actions.length;
            let granted = 0;
            Object.values(data.matrix[r.code] || {}).forEach((flags) =>
              Object.values(flags).forEach((v) => { if (v) granted++; })
            );
            const pct = Math.round((granted / Math.max(1, totalSlots)) * 100);
            return (
              <div key={r.code} className="rounded-xl border border-border bg-card p-4 space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-semibold text-text">{r.name}</span>
                  <Badge tone="primary">{r.code}</Badge>
                </div>
                <p className="text-xs text-text-muted leading-relaxed">{r.description}</p>
                <div>
                  <div className="flex justify-between text-[11px] text-text-muted mb-1">
                    <span>{tr("Permission Coverage")}</span>
                    <span className="tabular-nums font-semibold text-text">{pct}% ({granted}/{totalSlots})</span>
                  </div>
                  <div className="h-2 rounded-full bg-card-muted overflow-hidden">
                    <div className="h-full bg-primary rounded-full" style={{ width: `${pct}%` }} />
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
