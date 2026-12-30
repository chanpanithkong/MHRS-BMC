"use client";

import React, { useEffect, useRef, useState } from "react";
import { ChevronDown, Check } from "lucide-react";
import { getLocale, setLocale, type Locale } from "@/lib/i18n";

function FlagIcon({ locale }: { locale: Locale }) {
  if (locale === "km") {
    return (
      <svg viewBox="0 0 30 20" className="w-5 h-3.5 rounded-[2px] shrink-0 border border-border/60" aria-hidden="true">
        <rect width="30" height="20" fill="#032EA1" />
        <rect y="5" width="30" height="10" fill="#E00025" />
        <path d="M11 13h8v-1.5h-1v-2l-1-1v-1h-1v1h-2v-1h-1v1l-1 1v2h-1V13z" fill="#FFFFFF" />
      </svg>
    );
  }
  if (locale === "zh") {
    return (
      <svg viewBox="0 0 30 20" className="w-5 h-3.5 rounded-[2px] shrink-0 border border-border/60" aria-hidden="true">
        <rect width="30" height="20" fill="#DE2910" />
        <polygon points="5,2.5 5.9,5.3 8.8,5.3 6.5,7 7.4,9.8 5,8.1 2.6,9.8 3.5,7 1.2,5.3 4.1,5.3" fill="#FFDE00" />
        <circle cx="10.5" cy="3" r="0.8" fill="#FFDE00" />
        <circle cx="12" cy="5.2" r="0.8" fill="#FFDE00" />
        <circle cx="12" cy="8" r="0.8" fill="#FFDE00" />
        <circle cx="10.5" cy="10.2" r="0.8" fill="#FFDE00" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 30 20" className="w-5 h-3.5 rounded-[2px] shrink-0 border border-border/60" aria-hidden="true">
      <rect width="30" height="20" fill="#012169" />
      <path d="M0 0L30 20M30 0L0 20" stroke="#FFFFFF" strokeWidth="3.5" />
      <path d="M0 0L30 20M30 0L0 20" stroke="#C8102E" strokeWidth="1.8" />
      <path d="M15 0V20M0 10H30" stroke="#FFFFFF" strokeWidth="5.5" />
      <path d="M15 0V20M0 10H30" stroke="#C8102E" strokeWidth="3" />
    </svg>
  );
}

const OPTIONS: { code: Locale; label: string; short: string }[] = [
  { code: "en", label: "English", short: "EN" },
  { code: "km", label: "ភាសាខ្មែរ", short: "KM" },
  { code: "zh", label: "中文", short: "ZH" },
];

export function LanguageSwitcher() {
  const [open, setOpen] = useState(false);
  const [current, setCurrent] = useState<Locale>("en");
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setCurrent(getLocale());
  }, []);

  useEffect(() => {
    if (!open) return;
    const onDoc = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onKey, true);
    return () => {
      document.removeEventListener("mousedown", onDoc);
      document.removeEventListener("keydown", onKey, true);
    };
  }, [open]);

  const active = OPTIONS.find((o) => o.code === current) || OPTIONS[0];

  return (
    <div ref={ref} className="relative shrink-0">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="h-9 px-2.5 rounded-lg border border-border bg-card hover:bg-card-muted flex items-center gap-1.5 text-xs font-medium text-text whitespace-nowrap shrink-0 cursor-pointer"
        aria-haspopup="listbox"
        aria-expanded={open}
      >
        <FlagIcon locale={active.code} />
        <span>{active.short}</span>
        <ChevronDown className="w-3.5 h-3.5 text-text-muted" />
      </button>
      {open && (
        <div
          role="listbox"
          className="absolute right-0 mt-1.5 w-40 rounded-xl border border-border bg-card shadow-lg py-1 z-[130]"
        >
          {OPTIONS.map((opt) => (
            <button
              key={opt.code}
              type="button"
              role="option"
              aria-selected={opt.code === current}
              onClick={() => {
                setOpen(false);
                if (opt.code !== current) setLocale(opt.code);
              }}
              className="w-full px-3 py-2 text-left text-xs hover:bg-card-muted flex items-center justify-between gap-2 text-text khmer-safe cursor-pointer"
            >
              <span className="flex items-center gap-2">
                <FlagIcon locale={opt.code} />
                <span>{opt.label}</span>
              </span>
              {opt.code === current && <Check className="w-3.5 h-3.5 text-primary" />}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
