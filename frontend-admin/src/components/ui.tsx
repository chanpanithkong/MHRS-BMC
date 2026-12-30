"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { ChevronDown, Check, Search, X, ArrowUpDown } from "lucide-react";
import { tr } from "@/lib/i18n";

export function useDismissPopover(open: boolean, onClose: () => void, ref: React.RefObject<HTMLElement | null>) {
  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) onClose();
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey, true);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey, true);
    };
  }, [open, onClose, ref]);
}

export function Tooltip({ content, children }: { content: string; children: React.ReactNode }) {
  const [visible, setVisible] = useState(false);
  const [pos, setPos] = useState({ top: 0, left: 0 });
  const wrapRef = useRef<HTMLSpanElement>(null);

  const show = () => {
    if (!wrapRef.current) return;
    const r = wrapRef.current.getBoundingClientRect();
    const top = r.top > 42 ? r.top - 8 : r.bottom + 8;
    const left = Math.min(window.innerWidth - 120, Math.max(80, r.left + r.width / 2));
    setPos({ top, left });
    setVisible(true);
  };

  return (
    <span
      ref={wrapRef}
      onMouseEnter={show}
      onMouseLeave={() => setVisible(false)}
      className="inline-flex items-center"
    >
      {children}
      {visible &&
        typeof document !== "undefined" &&
        createPortal(
          <div
            style={{ top: pos.top, left: pos.left, transform: "translate(-50%, -100%)" }}
            className="fixed z-[140] px-2.5 py-1 rounded-md bg-text text-bg text-[11px] font-medium shadow-lg pointer-events-none whitespace-nowrap"
          >
            {tr(content)}
          </div>,
          document.body
        )}
    </span>
  );
}

export function PageHeader({
  icon: Icon,
  title,
  subtitle,
  action,
}: {
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
      <div className="flex items-center gap-3 min-w-0">
        <div className="w-10 h-10 rounded-xl bg-accent text-primary flex items-center justify-center shrink-0">
          <Icon className="w-5 h-5" />
        </div>
        <div className="min-w-0">
          <h1 className="text-lg font-semibold text-text truncate khmer-safe">{tr(title)}</h1>
          {subtitle && <p className="text-xs text-text-muted truncate khmer-safe">{tr(subtitle)}</p>}
        </div>
      </div>
      {action && <div className="flex items-center gap-2 shrink-0">{action}</div>}
    </div>
  );
}

export function StatCard({
  label,
  value,
  subvalue,
  footer,
  icon: Icon,
  accent = "primary",
}: {
  label: string;
  value: string | number;
  subvalue?: string;
  footer?: string;
  icon?: React.ComponentType<{ className?: string }>;
  accent?: "primary" | "success" | "warning" | "danger" | "info";
}) {
  const accentMap = {
    primary: "bg-accent text-primary",
    success: "bg-success-soft text-success",
    warning: "bg-warning-soft text-warning",
    danger: "bg-danger-soft text-danger",
    info: "bg-info-soft text-info",
  };
  return (
    <div className="relative h-full overflow-hidden rounded-xl border border-border bg-gradient-to-b from-card to-card-muted/35 p-4 shadow-[0_1px_2px_0_rgb(0_0_0/0.04)] transition-all hover:-translate-y-px hover:border-primary/30 hover:shadow-md">
      <div className="flex items-start justify-between gap-3">
        <p className="text-xs font-medium text-text-muted khmer-safe">{tr(label)}</p>
        {Icon && (
          <span className={`grid size-8 shrink-0 place-items-center rounded-lg ${accentMap[accent]}`}>
            <Icon className="w-4 h-4" />
          </span>
        )}
      </div>
      <div className="mt-2 text-2xl font-semibold tracking-tight text-text tabular-nums truncate">{value}</div>
      {subvalue && <p className="mt-0.5 text-xs font-medium text-text-muted tabular-nums truncate khmer-safe">{subvalue}</p>}
      {footer && <div className="mt-2 border-t border-border/60 pt-2 text-[11px] text-text-muted khmer-safe">{tr(footer)}</div>}
    </div>
  );
}

export function Section({
  title,
  description,
  actions,
  flush = false,
  children,
}: {
  title: string;
  description?: string;
  actions?: React.ReactNode;
  flush?: boolean;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border border-border bg-card shadow-[0_1px_2px_0_rgb(0_0_0/0.04)] overflow-hidden">
      <div className="px-4 py-3 border-b border-border flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold text-text khmer-safe">{tr(title)}</h2>
          {description && <p className="text-xs text-text-muted khmer-safe">{tr(description)}</p>}
        </div>
        {actions && <div className="flex items-center gap-2">{actions}</div>}
      </div>
      <div className={flush ? "" : "p-4"}>{children}</div>
    </div>
  );
}

export function Badge({
  tone = "neutral",
  dot = false,
  children,
}: {
  tone?: "neutral" | "success" | "warning" | "danger" | "info" | "primary";
  dot?: boolean;
  children: React.ReactNode;
}) {
  const styles = {
    neutral: "border-border bg-card-muted text-text-muted",
    success: "border-success/25 bg-success-soft text-success",
    warning: "border-warning/30 bg-warning-soft text-warning",
    danger: "border-danger/25 bg-danger-soft text-danger",
    info: "border-info/25 bg-info-soft text-info",
    primary: "border-primary/25 bg-accent text-primary",
  };
  const label = typeof children === "string" ? tr(children) : children;
  return (
    <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full border text-[11px] font-medium whitespace-nowrap khmer-safe ${styles[tone]}`}>
      {dot && <span className="w-1.5 h-1.5 rounded-full bg-current" />}
      {label}
    </span>
  );
}

export function FieldLabel({ children }: { children: React.ReactNode }) {
  return (
    <label className="block text-xs font-medium text-text-muted mb-1 khmer-safe">
      {typeof children === "string" ? tr(children) : children}
    </label>
  );
}

export function Input({
  className = "",
  placeholder,
  ...props
}: React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      {...props}
      placeholder={placeholder ? tr(placeholder) : undefined}
      className={`w-full h-9 px-3 rounded-lg border border-border bg-card text-xs text-text placeholder:text-text-muted focus:outline-none focus:ring-2 focus:ring-primary/30 ${className}`}
    />
  );
}

export interface SelectOption {
  value: string;
  label: string;
}

export function Select({
  value,
  onChange,
  options,
  placeholder = "Select option",
  compact = false,
  searchable,
  className = "",
}: {
  value: string;
  onChange: (val: string) => void;
  options: SelectOption[];
  placeholder?: string;
  compact?: boolean;
  searchable?: boolean;
  className?: string;
}) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [coords, setCoords] = useState({ top: 0, left: 0, width: 200 });
  const btnRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  const showSearch = searchable ?? options.length >= 8;
  const filtered = useMemo(() => {
    if (!query.trim()) return options;
    const q = query.toLowerCase();
    return options.filter((o) => tr(o.label).toLowerCase().includes(q) || o.value.toLowerCase().includes(q));
  }, [options, query]);

  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => {
      if (
        btnRef.current &&
        !btnRef.current.contains(e.target as Node) &&
        menuRef.current &&
        !menuRef.current.contains(e.target as Node)
      ) {
        setOpen(false);
      }
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey, true);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey, true);
    };
  }, [open]);

  const toggle = () => {
    if (!open && btnRef.current) {
      const r = btnRef.current.getBoundingClientRect();
      const spaceBelow = window.innerHeight - r.bottom;
      const top = spaceBelow < 220 && r.top > 220 ? r.top - 220 : r.bottom + 4;
      setCoords({ top, left: r.left, width: Math.max(r.width, 180) });
      setQuery("");
    }
    setOpen((v) => !v);
  };

  const active = options.find((o) => o.value === value);

  return (
    <div className={`relative ${className}`}>
      <button
        ref={btnRef}
        type="button"
        onClick={toggle}
        className={`w-full ${compact ? "h-8 px-2.5" : "h-9 px-3"} rounded-lg border border-border bg-card hover:bg-card-muted flex items-center justify-between gap-2 text-xs text-text cursor-pointer`}
      >
        <span className="truncate khmer-safe">{active ? tr(active.label) : tr(placeholder)}</span>
        <ChevronDown className="w-3.5 h-3.5 text-text-muted shrink-0" />
      </button>
      {open &&
        typeof document !== "undefined" &&
        createPortal(
          <div
            ref={menuRef}
            style={{ top: coords.top, left: coords.left, width: coords.width }}
            className="fixed z-[130] rounded-xl border border-border bg-card shadow-xl overflow-hidden"
          >
            {showSearch && (
              <div className="p-2 border-b border-border flex items-center gap-1.5">
                <Search className="w-3.5 h-3.5 text-text-muted shrink-0" />
                <input
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder={tr("Search...")}
                  className="w-full text-xs bg-transparent text-text focus:outline-none"
                  autoFocus
                />
              </div>
            )}
            <div className="max-h-56 overflow-y-auto py-1">
              {filtered.map((opt) => (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => {
                    onChange(opt.value);
                    setOpen(false);
                  }}
                  className="w-full px-3 py-1.5 text-left text-xs hover:bg-card-muted flex items-center justify-between gap-2 text-text khmer-safe cursor-pointer"
                >
                  <span className="truncate">{tr(opt.label)}</span>
                  {opt.value === value && <Check className="w-3.5 h-3.5 text-primary shrink-0" />}
                </button>
              ))}
              {filtered.length === 0 && (
                <div className="px-3 py-2 text-xs text-text-muted">{tr("No matching options")}</div>
              )}
            </div>
          </div>,
          document.body
        )}
    </div>
  );
}

export function Th({
  children,
  align = "left",
  sortable = false,
  onSort,
}: {
  children: React.ReactNode;
  align?: "left" | "right" | "center";
  sortable?: boolean;
  onSort?: () => void;
}) {
  const alignCls = align === "right" ? "text-right" : align === "center" ? "text-center" : "text-left";
  return (
    <th
      onClick={sortable ? onSort : undefined}
      className={`px-3.5 py-2.5 text-[11px] font-semibold uppercase tracking-wide text-text-muted bg-card-muted/60 border-b border-border whitespace-nowrap ${alignCls} ${sortable ? "cursor-pointer hover:text-text" : ""}`}
    >
      <span className="inline-flex items-center gap-1 khmer-safe">
        {typeof children === "string" ? tr(children) : children}
        {sortable && <ArrowUpDown className="w-3 h-3 opacity-60" />}
      </span>
    </th>
  );
}

export function TableEmpty({ colSpan, message = "No records found" }: { colSpan: number; message?: string }) {
  return (
    <tr>
      <td colSpan={colSpan} className="px-4 py-8 text-center text-xs text-text-muted khmer-safe">
        {tr(message)}
      </td>
    </tr>
  );
}

export function Modal({
  open,
  onClose,
  title,
  children,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  children: React.ReactNode;
}) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey, true);
    return () => document.removeEventListener("keydown", onKey, true);
  }, [open, onClose]);

  if (!open || typeof document === "undefined") return null;

  return createPortal(
    <div className="fixed inset-0 z-[120] bg-black/50 backdrop-blur-[1px] flex items-center justify-center p-4">
      <div className="w-full max-w-lg rounded-2xl border border-border bg-card shadow-2xl overflow-hidden">
        <div className="px-4 py-3 border-b border-border flex items-center justify-between">
          <h3 className="text-sm font-semibold text-text khmer-safe">{tr(title)}</h3>
          <button
            type="button"
            onClick={onClose}
            className="w-7 h-7 rounded-lg hover:bg-card-muted flex items-center justify-center text-text-muted cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="p-4 max-h-[80vh] overflow-y-auto">{children}</div>
      </div>
    </div>,
    document.body
  );
}

export function PaginationBar({
  page,
  total,
  pageSize,
  onPageChange,
}: {
  page: number;
  total: number;
  pageSize: number;
  onPageChange: (p: number) => void;
}) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  return (
    <div className="px-4 py-2.5 border-t border-border flex items-center justify-between text-xs text-text-muted">
      <span className="tabular-nums">
        {tr("Showing")} {Math.min(total, (page - 1) * pageSize + 1)}–{Math.min(total, page * pageSize)} {tr("of")} {total}
      </span>
      <div className="flex items-center gap-1.5">
        <button
          type="button"
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
          className="h-7 px-2.5 rounded-md border border-border bg-card hover:bg-card-muted disabled:opacity-40 cursor-pointer"
        >
          {tr("Previous")}
        </button>
        <span className="px-2 tabular-nums">
          {page} / {pages}
        </span>
        <button
          type="button"
          disabled={page >= pages}
          onClick={() => onPageChange(page + 1)}
          className="h-7 px-2.5 rounded-md border border-border bg-card hover:bg-card-muted disabled:opacity-40 cursor-pointer"
        >
          {tr("Next")}
        </button>
      </div>
    </div>
  );
}
