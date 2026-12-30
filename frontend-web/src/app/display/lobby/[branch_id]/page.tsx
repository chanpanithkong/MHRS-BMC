"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Building2, Clock, MapPin } from "lucide-react";
import { publicFetch } from "@/lib/api";
import { tr } from "@/lib/i18n";

function fmtIctTime(iso: string) {
  return new Date(iso).toLocaleTimeString("en-GB", {
    timeZone: "Asia/Phnom_Penh",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function fmtIctDate(iso: string) {
  return new Date(iso).toLocaleDateString("en-GB", {
    timeZone: "Asia/Phnom_Penh",
    day: "2-digit",
    month: "short",
  });
}

export default function LobbySignagePage() {
  const params = useParams();
  const branchId = String(params?.branch_id || "");
  const [data, setData] = useState<any>(null);

  const load = () => {
    if (!branchId) return;
    publicFetch(`/public/display/lobby/${branchId}`).then(setData).catch(() => {});
  };

  useEffect(() => {
    load();
    const timer = setInterval(load, 15000);
    return () => clearInterval(timer);
  }, [branchId]);

  if (!data) {
    return <div className="min-h-screen bg-slate-950 text-white flex items-center justify-center text-sm">Loading Lobby TV Board...</div>;
  }

  return (
    <div className="min-h-screen bg-slate-950 text-white p-8 flex flex-col justify-between gap-6">
      <div className="flex items-center justify-between border-b border-white/15 pb-5">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-2xl bg-blue-600 flex items-center justify-center">
            <Building2 className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold">{data.branch.name_en}</h1>
            <div className="text-sm text-sky-300 khmer-safe">{data.branch.name_kh}</div>
          </div>
        </div>
        <div className="text-right">
          <div className="text-xs uppercase tracking-widest text-slate-400">{tr("Today's Events Schedule")}</div>
          <div className="text-xl font-mono font-bold tabular-nums">{new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</div>
        </div>
      </div>

      <div className="flex-1 space-y-3">
        {(data.events || []).map((ev: any) => (
          <div key={ev.booking_no} className="p-5 rounded-2xl bg-white/5 border border-white/10 flex flex-wrap items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="text-lg font-bold text-white">{ev.event_title}</div>
              <div className="text-sm text-sky-300 flex items-center gap-3">
                <span className="flex items-center gap-1"><MapPin className="w-4 h-4" />{ev.room_name_en} ({ev.floor})</span>
                <span className="khmer-safe opacity-80">{ev.room_name_kh}</span>
              </div>
            </div>
            <div className="flex items-center gap-4">
              <div className="text-base font-mono tabular-nums flex items-center gap-1.5 text-slate-200">
                <Clock className="w-4 h-4 text-sky-400" />
                {fmtIctDate(ev.start_time)} • {fmtIctTime(ev.start_time)} – {fmtIctTime(ev.end_time)}
              </div>
              <span
                className={`px-3 py-1 rounded-full text-xs font-bold uppercase ${
                  ev.status === "checked_in" ? "bg-emerald-500/20 text-emerald-300" : "bg-sky-500/20 text-sky-300"
                }`}
              >
                {ev.status.replace("_", " ")}
              </span>
            </div>
          </div>
        ))}
      </div>

      {/* Announcements Ticker */}
      {(data.announcements || []).length > 0 && (
        <div className="p-4 rounded-2xl bg-blue-950/70 border border-blue-500/30">
          <div className="text-sm font-bold text-sky-200">{data.announcements[0].title_en}</div>
          <div className="text-xs text-slate-300 mt-0.5 khmer-safe">
            {data.announcements[0].body_en} {data.announcements[0].body_kh ? `• ${data.announcements[0].body_kh}` : ""}
          </div>
        </div>
      )}
    </div>
  );
}
