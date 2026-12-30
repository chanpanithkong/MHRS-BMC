"use client";

import React, { useEffect, useState } from "react";
import { ExternalLink, Plus, Radio, Tv } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Badge, FieldLabel, Input, Modal, PageHeader, Section, TableEmpty, Th } from "@/components/ui";
import { apiFetch } from "@/lib/api";
import { tr, tStatus } from "@/lib/i18n";

export default function SignagePage() {
  const [devices, setDevices] = useState<any[]>([]);
  const [announcements, setAnnouncements] = useState<any[]>([]);
  const [annOpen, setAnnOpen] = useState(false);
  const [form, setForm] = useState({ title_en: "", title_kh: "", body_en: "", body_kh: "" });

  const load = async () => {
    const [dRes, aRes] = await Promise.all([
      apiFetch<{ items: any[] }>("/signage/devices"),
      apiFetch<{ items: any[] }>("/signage/announcements"),
    ]);
    setDevices(dRes.items || []);
    setAnnouncements(aRes.items || []);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const createAnnouncement = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/signage/announcements", { method: "POST", body: JSON.stringify(form) });
    setAnnOpen(false);
    setForm({ title_en: "", title_kh: "", body_en: "", body_kh: "" });
    await load();
  };

  const webOrigin = typeof window !== "undefined" ? window.location.origin.replace(":8081", ":8080").replace(":3001", ":3000") : "http://localhost:8080";

  return (
    <AppShell>
      <PageHeader
        icon={Tv}
        title="Door Tablets & Lobby Signage"
        subtitle="Manage paired room door tablets, lobby TV schedules and bilingual welcome announcements"
        action={
          <button
            type="button"
            onClick={() => setAnnOpen(true)}
            className="h-9 px-3 rounded-xl bg-primary text-primary-fg text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            {tr("New Announcement")}
          </button>
        }
      />

      <div className="space-y-5">
        <Section title="Paired Signage Devices" description="Live 60-second heartbeat monitoring across door tablets and lobby TVs" flush>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr>
                  <Th>Device Name</Th>
                  <Th>Type</Th>
                  <Th>Location</Th>
                  <Th>Battery</Th>
                  <Th>Status</Th>
                  <Th align="right">Live Display</Th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {devices.map((d) => {
                  const displayUrl =
                    d.device_type === "door_tablet" && d.room_id
                      ? `${webOrigin}/en/display/room/${d.room_id}`
                      : `${webOrigin}/en/display/lobby/${d.branch_id}`;
                  return (
                    <tr key={d.id} className="hover:bg-card-muted/40">
                      <td className="px-3.5 py-2.5 font-medium text-text flex items-center gap-2">
                        <Radio className="w-3.5 h-3.5 text-primary" />
                        {d.device_name}
                      </td>
                      <td className="px-3.5 py-2.5 capitalize text-text-muted">{d.device_type.replace("_", " ")}</td>
                      <td className="px-3.5 py-2.5 text-text">{d.room_name_en} ({d.branch_code})</td>
                      <td className="px-3.5 py-2.5 tabular-nums">{d.battery_pct != null ? `${d.battery_pct}%` : "AC"}</td>
                      <td className="px-3.5 py-2.5">
                        <Badge tone={d.status === "online" ? "success" : "danger"} dot>{tStatus(d.status)}</Badge>
                      </td>
                      <td className="px-3.5 py-2.5 text-right">
                        <a
                          href={displayUrl}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-accent text-primary text-[11px] font-medium"
                        >
                          {tr("Open Display")}
                          <ExternalLink className="w-3 h-3" />
                        </a>
                      </td>
                    </tr>
                  );
                })}
                {devices.length === 0 && <TableEmpty colSpan={6} message="No signage devices registered" />}
              </tbody>
            </table>
          </div>
        </Section>

        <Section title="Lobby Bilingual Announcements" description="Displayed on 16:9 Lobby Signage TVs">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {announcements.map((a) => (
              <div key={a.id} className="p-3.5 rounded-xl border border-border bg-card-muted/30 space-y-1">
                <div className="text-xs font-semibold text-text">{a.title_en}</div>
                {a.title_kh && <div className="text-xs text-primary khmer-safe">{a.title_kh}</div>}
                <p className="text-xs text-text-muted">{a.body_en}</p>
              </div>
            ))}
          </div>
        </Section>
      </div>

      <Modal open={annOpen} onClose={() => setAnnOpen(false)} title="Publish Lobby Announcement">
        <form onSubmit={createAnnouncement} className="space-y-3">
          <div>
            <FieldLabel>Headline (English)</FieldLabel>
            <Input required value={form.title_en} onChange={(e) => setForm({ ...form, title_en: e.target.value })} placeholder="Welcome delegates" />
          </div>
          <div>
            <FieldLabel>Headline (Khmer)</FieldLabel>
            <Input value={form.title_kh} onChange={(e) => setForm({ ...form, title_kh: e.target.value })} placeholder="សូមស្វាគមន៍" />
          </div>
          <div>
            <FieldLabel>Message (English)</FieldLabel>
            <Input value={form.body_en} onChange={(e) => setForm({ ...form, body_en: e.target.value })} placeholder="Event directions or welcome note" />
          </div>
          <div className="pt-2 flex justify-end gap-2">
            <button type="button" onClick={() => setAnnOpen(false)} className="h-9 px-3 rounded-lg border border-border text-xs cursor-pointer">
              {tr("Cancel")}
            </button>
            <button type="submit" className="h-9 px-4 rounded-lg bg-primary text-primary-fg text-xs font-semibold cursor-pointer">
              {tr("Publish")}
            </button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
