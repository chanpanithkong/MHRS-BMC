"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Calendar, Car, MapPin, QrCode } from "lucide-react";
import { QRCodeSVG } from "qrcode.react";
import { PublicShell } from "@/components/public-shell";
import { publicFetch } from "@/lib/api";
import { tr } from "@/lib/i18n";

export default function MeetingBriefPage() {
  const params = useParams();
  const token = String(params?.share_token || "");
  const [brief, setBrief] = useState<any>(null);

  useEffect(() => {
    if (!token) return;
    publicFetch(`/public/brief/${token}`).then(setBrief).catch(() => {});
  }, [token]);

  return (
    <PublicShell>
      <div className="max-w-2xl mx-auto px-4 py-8">
        {!brief ? (
          <div className="h-64 rounded-2xl skeleton-shimmer" />
        ) : (
          <div className="rounded-2xl border border-border bg-card p-6 space-y-5 shadow-xs">
            <div>
              <div className="text-xs font-mono text-primary font-semibold">{brief.booking_no}</div>
              <h1 className="text-xl font-bold text-text mt-1">{brief.title_en}</h1>
              <div className="text-xs text-text-muted mt-1 flex items-center gap-2">
                <Calendar className="w-3.5 h-3.5" />
                {brief.start_time.replace("T", " ").slice(0, 16)} – {brief.end_time.slice(11, 16)} • {brief.room.name_en} ({brief.room.floor})
              </div>
            </div>

            <div className="p-4 rounded-xl bg-card-muted/50 space-y-2 text-xs">
              <div className="font-semibold text-text">{tr("Agenda & Event Notes")}</div>
              <p className="text-text-muted">{brief.agenda_en}</p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              <div className="p-3.5 rounded-xl border border-border space-y-1">
                <div className="font-semibold text-text flex items-center gap-1.5"><MapPin className="w-3.5 h-3.5 text-primary" />{brief.branch.name_en}</div>
                <div className="text-text-muted">{brief.branch.address_en}</div>
                {brief.branch.map_url && (
                  <a href={brief.branch.map_url} target="_blank" rel="noreferrer" className="text-primary hover:underline inline-block pt-1">
                    {tr("Open Google Maps")}
                  </a>
                )}
              </div>
              <div className="p-3.5 rounded-xl border border-border space-y-1">
                <div className="font-semibold text-text flex items-center gap-1.5"><Car className="w-3.5 h-3.5 text-primary" />{tr("Parking Information")}</div>
                <div className="text-text-muted">{brief.branch.parking_info_en}</div>
              </div>
            </div>

            <div className="p-4 rounded-xl border border-dashed border-primary/40 bg-accent/30 text-center space-y-2.5">
              <div className="text-xs font-semibold text-primary flex items-center justify-center gap-1.5">
                <QrCode className="w-4 h-4" />
                {tr("Host Door-Tablet Check-In Token")}
              </div>
              <div className="inline-block p-3 rounded-xl bg-white border border-border">
                <QRCodeSVG value={brief.checkin_token} size={132} level="M" />
              </div>
              <div className="font-mono text-sm font-bold text-text">{brief.checkin_token}</div>
            </div>
          </div>
        )}
      </div>
    </PublicShell>
  );
}
