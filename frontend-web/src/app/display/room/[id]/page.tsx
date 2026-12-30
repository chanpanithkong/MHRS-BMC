"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { CheckCircle2, Clock, Wifi } from "lucide-react";
import { QRCodeSVG } from "qrcode.react";
import { publicFetch } from "@/lib/api";
import { tr } from "@/lib/i18n";

function fmtIct(iso: string) {
  return new Date(iso).toLocaleTimeString("en-GB", {
    timeZone: "Asia/Phnom_Penh",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function DoorTabletDisplayPage() {
  const params = useParams();
  const roomId = String(params?.id || "");
  const [data, setData] = useState<any>(null);
  const [token, setToken] = useState("");
  const [msg, setMsg] = useState("");

  const load = () => {
    if (!roomId) return;
    publicFetch(`/public/display/room/${roomId}`).then(setData).catch(() => {});
  };

  useEffect(() => {
    load();
    const timer = setInterval(load, 15000);
    return () => clearInterval(timer);
  }, [roomId]);

  const handleCheckin = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    try {
      const res = await publicFetch(`/public/display/room/${roomId}/checkin`, {
        method: "POST",
        body: JSON.stringify({ checkin_token: token }),
      });
      setMsg(`Checked in: ${res.booking_no}`);
      setToken("");
      load();
    } catch (err: any) {
      setMsg(err.message);
    }
  };

  if (!data) {
    return <div className="min-h-screen bg-slate-950 text-white flex items-center justify-center text-sm">Loading Door Tablet...</div>;
  }

  const bgClass =
    data.display_state === "green"
      ? "bg-emerald-700"
      : data.display_state === "red"
      ? "bg-red-700"
      : "bg-amber-600";

  return (
    <div className={`min-h-screen ${bgClass} text-white p-8 flex flex-col justify-between`}>
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="text-sm uppercase tracking-widest opacity-85">{data.branch_name_en}</div>
          <h1 className="text-4xl font-bold mt-1">{data.room.name_en}</h1>
          <div className="text-xl opacity-90 khmer-safe mt-1">{data.room.name_kh} • {data.room.floor}</div>
        </div>
        <div className="px-5 py-2.5 rounded-2xl bg-black/25 text-lg font-bold tracking-wide">
          {tr(data.state_label)}
        </div>
      </div>

      <div className="my-8 grid grid-cols-1 lg:grid-cols-3 gap-6 items-center">
        <div className="lg:col-span-2 p-6 rounded-3xl bg-black/25 backdrop-blur-md space-y-4">
          {data.current_booking ? (
            <>
              <div className="text-xs uppercase tracking-wider opacity-80">{tr("Current Session")}</div>
              <div className="text-3xl font-bold">{data.current_booking.event_title}</div>
              <div className="text-sm opacity-90 flex items-center gap-2 tabular-nums">
                <Clock className="w-4 h-4" />
                {fmtIct(data.current_booking.start_time)} – {fmtIct(data.current_booking.end_time)} ICT ({data.current_booking.booking_no})
              </div>
              {data.current_booking.can_checkin && (
                <form onSubmit={handleCheckin} className="flex flex-wrap gap-2 pt-2">
                  <input
                    required
                    value={token}
                    onChange={(e) => setToken(e.target.value)}
                    placeholder={tr("Enter Host Check-In Token")}
                    className="h-11 px-4 rounded-xl bg-white text-slate-900 text-sm flex-1 min-w-[200px]"
                  />
                  <button type="submit" className="h-11 px-5 rounded-xl bg-slate-950 text-white text-sm font-bold flex items-center gap-2 cursor-pointer">
                    <CheckCircle2 className="w-4 h-4" />
                    {tr("Host Check-In")}
                  </button>
                </form>
              )}
              {msg && <div className="text-sm font-semibold text-amber-200">{msg}</div>}
            </>
          ) : (
            <div className="text-3xl font-bold">{tr("Room Available for Walk-In or Next Scheduled Event")}</div>
          )}
        </div>

        <div className="p-6 rounded-3xl bg-black/25 space-y-3 text-center">
          <div className="text-xs uppercase tracking-wider opacity-80 flex items-center justify-center gap-1.5">
            <Wifi className="w-4 h-4" /> {tr("Guest Wi-Fi")}
          </div>
          <div className="text-lg font-mono font-bold">{data.wifi_ssid}</div>
          <div className="inline-block p-3 rounded-2xl bg-white">
            <QRCodeSVG value={data.wifi_qr_payload} size={136} level="M" />
          </div>
        </div>
      </div>

      <div className="flex items-center justify-between text-xs opacity-80">
        <span>Mekong Pavilion Venues — Live Door Signage</span>
        <span>Auto-refresh 15s</span>
      </div>
    </div>
  );
}
