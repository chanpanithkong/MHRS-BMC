"use client";

import React, { useEffect, useState } from "react";
import { BarChart3, Download, FileSpreadsheet, Scale } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Badge, Input, PageHeader, Section, TableEmpty, Th } from "@/components/ui";
import { apiFetch, downloadFile, formatUsd } from "@/lib/api";
import { getLocale, tr } from "@/lib/i18n";

export default function ReportsPage() {
  const [mode, setMode] = useState<"explorer" | "journal">("explorer");
  const [catalog, setCatalog] = useState<any[]>([]);
  const [domain, setDomain] = useState("All");
  const [search, setSearch] = useState("");
  const [selectedCode, setSelectedCode] = useState("RPT-01");
  const [preview, setPreview] = useState<any>(null);
  const [journal, setJournal] = useState<any>(null);

  useEffect(() => {
    apiFetch<{ items: any[] }>("/reports/catalog")
      .then((res) => setCatalog(res.items || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (mode === "explorer") {
      apiFetch(`/reports/${selectedCode}?export_format=json`)
        .then(setPreview)
        .catch(() => {});
    } else {
      apiFetch("/billing/journal")
        .then(setJournal)
        .catch(() => {});
    }
  }, [mode, selectedCode]);

  const domains = ["All", ...Array.from(new Set(catalog.map((c) => c.domain)))];
  const filtered = catalog.filter(
    (c) =>
      (domain === "All" || c.domain === domain) &&
      (c.name.toLowerCase().includes(search.toLowerCase()) || c.code.toLowerCase().includes(search.toLowerCase()))
  );

  return (
    <AppShell>
      <PageHeader
        icon={BarChart3}
        title="Reports & Accounting Journal"
        subtitle="20 operational, catering, IT SLA and dual-currency financial reports with PDF/XLSX export"
        action={
          <div className="inline-flex h-9 rounded-xl border border-border bg-card-muted p-0.5">
            <button
              type="button"
              onClick={() => setMode("explorer")}
              className={`px-3 rounded-lg text-xs font-medium cursor-pointer khmer-safe ${
                mode === "explorer" ? "bg-card text-text shadow-xs" : "text-text-muted"
              }`}
            >
              {tr("Report Explorer")}
            </button>
            <button
              type="button"
              onClick={() => setMode("journal")}
              className={`px-3 rounded-lg text-xs font-medium cursor-pointer khmer-safe ${
                mode === "journal" ? "bg-card text-text shadow-xs" : "text-text-muted"
              }`}
            >
              {tr("Double-Entry Journal")}
            </button>
          </div>
        }
      />

      {mode === "explorer" ? (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          <div className="space-y-3">
            <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search reports..." />
            <div className="flex flex-wrap gap-1.5">
              {domains.map((d) => (
                <button
                  key={d}
                  type="button"
                  onClick={() => setDomain(d)}
                  className={`px-2.5 py-1 rounded-full text-[11px] font-medium border cursor-pointer ${
                    domain === d ? "border-primary bg-accent text-primary" : "border-border bg-card text-text-muted"
                  }`}
                >
                  {tr(d)}
                </button>
              ))}
            </div>
            <div className="space-y-1.5 max-h-[540px] overflow-y-auto pr-1">
              {filtered.map((r) => (
                <button
                  key={r.code}
                  type="button"
                  onClick={() => setSelectedCode(r.code)}
                  className={`w-full p-3 rounded-xl border text-left transition-colors cursor-pointer ${
                    selectedCode === r.code ? "border-primary bg-accent/40" : "border-border bg-card hover:bg-card-muted"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-text">{r.name}</span>
                    <Badge tone="neutral">{r.domain}</Badge>
                  </div>
                  <p className="text-[11px] text-text-muted mt-0.5">{r.description}</p>
                </button>
              ))}
            </div>
          </div>

          <div className="lg:col-span-2">
            <Section
              title={preview?.title || "Report Preview"}
              description="Live branch-scoped dataset ready for A4 PDF or native Excel export"
              actions={
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => downloadFile(`/reports/${selectedCode}?export_format=pdf&locale=${getLocale()}`, `${selectedCode}.pdf`)}
                    className="h-8 px-3 rounded-lg border border-border bg-card hover:bg-card-muted text-xs font-medium flex items-center gap-1.5 cursor-pointer"
                  >
                    <Download className="w-3.5 h-3.5" />
                    PDF
                  </button>
                  <button
                    type="button"
                    onClick={() => downloadFile(`/reports/${selectedCode}?export_format=xlsx`, `${selectedCode}.xlsx`)}
                    className="h-8 px-3 rounded-lg bg-primary text-primary-fg text-xs font-medium flex items-center gap-1.5 cursor-pointer"
                  >
                    <FileSpreadsheet className="w-3.5 h-3.5" />
                    Excel
                  </button>
                </div>
              }
              flush
            >
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr>
                      {(preview?.columns || []).map((c: string) => (
                        <Th key={c}>{c}</Th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {(preview?.rows || []).map((row: string[], i: number) => (
                      <tr key={i} className="hover:bg-card-muted/40">
                        {row.map((cell, j) => (
                          <td key={j} className="px-3.5 py-2.5 tabular-nums whitespace-nowrap text-text">
                            {cell}
                          </td>
                        ))}
                      </tr>
                    ))}
                    {(!preview?.rows || preview.rows.length === 0) && (
                      <TableEmpty colSpan={Math.max(1, preview?.columns?.length || 1)} message="No rows for selected period" />
                    )}
                  </tbody>
                </table>
              </div>
            </Section>
          </div>
        </div>
      ) : (
        <Section
          title={`Double-Entry Accounting Journal (${journal?.batch_no || "—"})`}
          description="Automated balanced trial balance export for external accounting"
          actions={
            journal && (
              <Badge tone={journal.balanced ? "success" : "danger"} dot>
                <Scale className="w-3 h-3 inline mr-1" />
                {journal.balanced ? "BALANCED" : "UNBALANCED"}
              </Badge>
            )
          }
          flush
        >
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr>
                  <Th>Account</Th>
                  <Th>Description</Th>
                  <Th align="right">Debit USD</Th>
                  <Th align="right">Credit USD</Th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {(journal?.lines || []).map((ln: any, i: number) => (
                  <tr key={i}>
                    <td className="px-3.5 py-2.5 font-mono font-semibold text-primary">{ln.account}</td>
                    <td className="px-3.5 py-2.5 text-text">{ln.name}</td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums">{formatUsd(ln.debit_usd)}</td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums">{formatUsd(ln.credit_usd)}</td>
                  </tr>
                ))}
                {journal && (
                  <tr className="bg-card-muted/60 font-bold">
                    <td colSpan={2} className="px-3.5 py-2.5 text-text">{tr("Total Trial Balance")}</td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums">{formatUsd(journal.total_debit_usd)}</td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums">{formatUsd(journal.total_credit_usd)}</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </Section>
      )}
    </AppShell>
  );
}
