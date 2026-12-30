"use client";

import React, { useEffect, useState } from "react";
import { Ban, CheckCircle2, CreditCard, DollarSign, Download, Plus, QrCode, RotateCcw } from "lucide-react";
import { QRCodeSVG } from "qrcode.react";
import { AppShell } from "@/components/app-shell";
import { Badge, FieldLabel, Input, Modal, PageHeader, Section, Select, TableEmpty, Th } from "@/components/ui";
import { apiFetch, downloadFile, formatKhr, formatUsd } from "@/lib/api";
import { getLocale, tr, tStatus } from "@/lib/i18n";

export default function BillingPage() {
  const [invoices, setInvoices] = useState<any[]>([]);
  const [payments, setPayments] = useState<any[]>([]);
  const [refunds, setRefunds] = useState<any[]>([]);
  const [bookings, setBookings] = useState<any[]>([]);
  const [khqrModal, setKhqrModal] = useState<any>(null);
  const [payModal, setPayModal] = useState<any>(null);
  const [payForm, setPayForm] = useState({ payment_method_code: "cash_usd", currency_code: "USD", amount_tendered: "", reference_no: "" });
  const [refundOpen, setRefundOpen] = useState(false);
  const [refundForm, setRefundForm] = useState({ booking_id: "", amount_usd: "50", reason: "" });
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  const load = async () => {
    const [iRes, pRes, rRes, bRes] = await Promise.all([
      apiFetch<{ items: any[] }>("/billing/invoices"),
      apiFetch<{ items: any[] }>("/billing/payments"),
      apiFetch<{ items: any[] }>("/billing/refunds"),
      apiFetch<{ items: any[] }>("/bookings"),
    ]);
    setInvoices(iRes.items || []);
    setPayments(pRes.items || []);
    setRefunds(rRes.items || []);
    setBookings(bRes.items || []);
    if (!refundForm.booking_id && bRes.items?.[0]) setRefundForm((f) => ({ ...f, booking_id: bRes.items[0].id }));
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const openKhqr = async (invoiceId: string) => {
    setError("");
    try {
      const tx = await apiFetch<any>("/billing/khqr", {
        method: "POST",
        body: JSON.stringify({ invoice_id: invoiceId, currency_code: "USD" }),
      });
      setKhqrModal(tx);
    } catch (err: any) {
      setError(err.message);
    }
  };

  const simulateKhqr = async () => {
    if (!khqrModal) return;
    const res = await apiFetch<any>(`/billing/khqr/${khqrModal.id}/simulate`, { method: "POST" });
    setKhqrModal(null);
    setNotice(`Settled ${res.payment_no} (${formatUsd(res.amount_usd)}) via Bakong KHQR`);
    await load();
  };

  const submitPayment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!payModal) return;
    setError("");
    try {
      const res = await apiFetch<any>("/billing/payments", {
        method: "POST",
        body: JSON.stringify({
          invoice_id: payModal.id,
          payment_method_code: payForm.payment_method_code,
          currency_code: payForm.currency_code,
          amount_tendered: Number(payForm.amount_tendered),
          reference_no: payForm.reference_no,
        }),
      });
      setPayModal(null);
      setNotice(`Recorded ${res.payment_no} (${formatUsd(res.amount_usd)})`);
      await load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const voidPayment = async (id: string) => {
    setError("");
    try {
      await apiFetch(`/billing/payments/${id}/void`, {
        method: "POST",
        body: JSON.stringify({ reason: "Voided by finance staff" }),
      });
      setNotice("Payment voided and invoice balance updated");
      await load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const createRefund = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const res = await apiFetch<any>("/billing/refunds", {
        method: "POST",
        body: JSON.stringify({
          booking_id: refundForm.booking_id,
          amount_usd: Number(refundForm.amount_usd),
          reason: refundForm.reason,
        }),
      });
      setRefundOpen(false);
      setRefundForm((f) => ({ ...f, reason: "" }));
      setNotice(`Refund ${res.refund_no} created (requires second approver)`);
      await load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const approveRefund = async (id: string) => {
    setError("");
    try {
      await apiFetch(`/billing/refunds/${id}/approve`, { method: "POST" });
      setNotice("Refund approved");
      await load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <AppShell>
      <PageHeader
        icon={CreditCard}
        title="Billing, KHQR & Refunds"
        subtitle="Unified dual-currency USD/KHR invoices, Bakong KHQR dynamic payments and two-person refund approvals"
        action={
          <button
            type="button"
            onClick={() => setRefundOpen(true)}
            className="h-9 px-3 rounded-xl bg-primary text-primary-fg text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            {tr("Request Refund")}
          </button>
        }
      />

      {notice && <div className="mb-4 p-3 rounded-xl border border-success/25 bg-success-soft text-success text-xs">{notice}</div>}
      {error && <div className="mb-4 p-3 rounded-xl border border-danger/25 bg-danger-soft text-danger text-xs">{error}</div>}

      <div className="space-y-5">
        <Section title="Unified Dual-Currency Invoices" description="Consolidated room, catering and AV equipment billing" flush>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr>
                  <Th>Invoice No</Th>
                  <Th>Booking</Th>
                  <Th>Customer</Th>
                  <Th align="right">Total USD</Th>
                  <Th align="right">Total KHR</Th>
                  <Th align="right">Balance USD</Th>
                  <Th>Status</Th>
                  <Th align="right">Actions</Th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {invoices.map((inv) => (
                  <tr key={inv.id} className="hover:bg-card-muted/40">
                    <td className="px-3.5 py-2.5 font-mono font-semibold text-primary">{inv.invoice_no}</td>
                    <td className="px-3.5 py-2.5 font-mono text-text-muted">{inv.booking_no || "—"}</td>
                    <td className="px-3.5 py-2.5 font-medium text-text">{inv.customer_name}</td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums font-medium">{formatUsd(inv.total_usd)}</td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums text-text-muted">{formatKhr(inv.total_khr)}</td>
                    <td className="px-3.5 py-2.5 text-right tabular-nums font-semibold">{formatUsd(inv.balance_usd)}</td>
                    <td className="px-3.5 py-2.5">
                      <Badge tone={inv.status === "paid" ? "success" : inv.status === "partially_paid" ? "warning" : "danger"} dot>
                        {tStatus(inv.status)}
                      </Badge>
                    </td>
                    <td className="px-3.5 py-2.5 text-right whitespace-nowrap space-x-1">
                      {inv.balance_usd > 0 && (
                        <>
                          <button type="button" onClick={() => openKhqr(inv.id)} className="px-2 py-1 rounded-md bg-accent text-primary text-[11px] font-medium cursor-pointer">
                            <QrCode className="w-3 h-3 inline mr-0.5" />{tr("KHQR")}
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setPayModal(inv);
                              setPayForm({ payment_method_code: "cash_usd", currency_code: "USD", amount_tendered: String(inv.balance_usd), reference_no: "" });
                            }}
                            className="px-2 py-1 rounded-md bg-success-soft text-success text-[11px] font-medium cursor-pointer"
                          >
                            <DollarSign className="w-3 h-3 inline mr-0.5" />{tr("Record Payment")}
                          </button>
                        </>
                      )}
                      <button
                        type="button"
                        onClick={() => downloadFile(`/billing/invoices/${inv.id}/pdf?locale=${getLocale()}`, `${inv.invoice_no}.pdf`)}
                        className="px-2 py-1 rounded-md border border-border bg-card hover:bg-card-muted text-[11px] font-medium cursor-pointer"
                      >
                        <Download className="w-3 h-3 inline mr-0.5" />PDF
                      </button>
                    </td>
                  </tr>
                ))}
                {invoices.length === 0 && <TableEmpty colSpan={8} message="No invoices issued" />}
              </tbody>
            </table>
          </div>
        </Section>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <Section title="Posted Payments" description="Bakong KHQR, Cash USD/KHR (100 KHR rounding) and Bank Transfers" flush>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr>
                    <Th>Payment No</Th>
                    <Th>Method</Th>
                    <Th align="right">Amount USD</Th>
                    <Th>Status</Th>
                    <Th align="right">Action</Th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {payments.slice(0, 12).map((p) => (
                    <tr key={p.id}>
                      <td className="px-3.5 py-2.5 font-mono text-primary">{p.payment_no}</td>
                      <td className="px-3.5 py-2.5 capitalize text-text-muted">{p.payment_method_code.replace("_", " ")}</td>
                      <td className="px-3.5 py-2.5 text-right tabular-nums font-medium">{formatUsd(p.amount_usd)}</td>
                      <td className="px-3.5 py-2.5"><Badge tone={p.status === "posted" ? "success" : "danger"}>{tStatus(p.status)}</Badge></td>
                      <td className="px-3.5 py-2.5 text-right">
                        {p.status === "posted" && (
                          <button type="button" onClick={() => voidPayment(p.id)} className="px-2 py-0.5 rounded bg-danger-soft text-danger text-[11px] cursor-pointer">
                            <Ban className="w-3 h-3 inline mr-0.5" />{tr("Void")}
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                  {payments.length === 0 && <TableEmpty colSpan={5} message="No payments recorded" />}
                </tbody>
              </table>
            </div>
          </Section>

          <Section title="Refund Approvals (Segregation of Duties)" description="Approver must differ from refund creator" flush>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr>
                    <Th>Refund No</Th>
                    <Th align="right">Amount USD</Th>
                    <Th>Status</Th>
                    <Th align="right">Action</Th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {refunds.map((r) => (
                    <tr key={r.id}>
                      <td className="px-3.5 py-2.5 font-mono text-primary">{r.refund_no}</td>
                      <td className="px-3.5 py-2.5 text-right tabular-nums font-medium">{formatUsd(r.amount_usd)}</td>
                      <td className="px-3.5 py-2.5"><Badge tone={r.status === "approved" ? "success" : "warning"}>{tStatus(r.status)}</Badge></td>
                      <td className="px-3.5 py-2.5 text-right">
                        {r.status === "draft" && (
                          <button type="button" onClick={() => approveRefund(r.id)} className="px-2 py-1 rounded-md bg-success-soft text-success text-[11px] font-medium cursor-pointer">
                            <RotateCcw className="w-3 h-3 inline mr-0.5" />{tr("Approve")}
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                  {refunds.length === 0 && <TableEmpty colSpan={4} message="No refund requests" />}
                </tbody>
              </table>
            </div>
          </Section>
        </div>
      </div>

      {/* Bakong KHQR Modal with Rendered QR SVG */}
      <Modal open={Boolean(khqrModal)} onClose={() => setKhqrModal(null)} title="Bakong KHQR Dynamic Payment">
        {khqrModal && (
          <div className="space-y-4 text-center">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-danger-soft text-danger text-xs font-semibold">
              Bakong KHQR • {khqrModal.mode.toUpperCase()}
            </div>
            <div className="text-2xl font-bold text-text tabular-nums">{formatUsd(khqrModal.amount_usd)}</div>
            <div className="inline-block p-4 rounded-2xl bg-white border border-border shadow-xs">
              <QRCodeSVG value={khqrModal.qr_payload} size={184} level="M" />
            </div>
            <div className="text-[11px] font-mono text-text-muted">MD5: {khqrModal.md5_hash}</div>
            {khqrModal.mode === "sandbox" && (
              <button
                type="button"
                onClick={simulateKhqr}
                className="w-full h-10 rounded-xl bg-success text-white text-xs font-semibold flex items-center justify-center gap-2 cursor-pointer"
              >
                <CheckCircle2 className="w-4 h-4" />
                {tr("Simulate Bakong Settlement")}
              </button>
            )}
          </div>
        )}
      </Modal>

      {/* Record Cash/Bank Payment Modal */}
      <Modal open={Boolean(payModal)} onClose={() => setPayModal(null)} title={`Record Payment (${payModal?.invoice_no || ""})`}>
        <form onSubmit={submitPayment} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <FieldLabel>Method</FieldLabel>
              <Select
                value={payForm.payment_method_code}
                onChange={(v) => setPayForm({ ...payForm, payment_method_code: v, currency_code: v === "cash_khr" ? "KHR" : "USD" })}
                options={[
                  { value: "cash_usd", label: "Cash (USD)" },
                  { value: "cash_khr", label: "Cash (KHR - 100 Riel Round)" },
                  { value: "bank_transfer", label: "Bank Transfer" },
                  { value: "corporate_credit", label: "Corporate Credit" },
                ]}
              />
            </div>
            <div>
              <FieldLabel>Amount Tendered</FieldLabel>
              <Input type="number" step="0.01" required value={payForm.amount_tendered} onChange={(e) => setPayForm({ ...payForm, amount_tendered: e.target.value })} />
            </div>
          </div>
          <div><FieldLabel>Reference Number</FieldLabel><Input value={payForm.reference_no} onChange={(e) => setPayForm({ ...payForm, reference_no: e.target.value })} placeholder="Receipt or bank ref" /></div>
          <div className="pt-2 flex justify-end gap-2">
            <button type="button" onClick={() => setPayModal(null)} className="h-9 px-3 rounded-lg border border-border text-xs cursor-pointer">{tr("Cancel")}</button>
            <button type="submit" className="h-9 px-4 rounded-lg bg-primary text-primary-fg text-xs font-semibold cursor-pointer">{tr("Post Payment")}</button>
          </div>
        </form>
      </Modal>

      {/* Request Refund Modal */}
      <Modal open={refundOpen} onClose={() => setRefundOpen(false)} title="Request Customer Refund">
        <form onSubmit={createRefund} className="space-y-3">
          <div>
            <FieldLabel>Booking</FieldLabel>
            <Select value={refundForm.booking_id} onChange={(v) => setRefundForm({ ...refundForm, booking_id: v })} options={bookings.map((b) => ({ value: b.id, label: `${b.booking_no} — ${b.event_title}` }))} />
          </div>
          <div><FieldLabel>Amount USD</FieldLabel><Input type="number" step="0.01" required value={refundForm.amount_usd} onChange={(e) => setRefundForm({ ...refundForm, amount_usd: e.target.value })} /></div>
          <div><FieldLabel>Reason</FieldLabel><Input required value={refundForm.reason} onChange={(e) => setRefundForm({ ...refundForm, reason: e.target.value })} placeholder="Cancellation or overpayment reason" /></div>
          <div className="pt-2 flex justify-end gap-2">
            <button type="button" onClick={() => setRefundOpen(false)} className="h-9 px-3 rounded-lg border border-border text-xs cursor-pointer">{tr("Cancel")}</button>
            <button type="submit" className="h-9 px-4 rounded-lg bg-primary text-primary-fg text-xs font-semibold cursor-pointer">{tr("Submit Request")}</button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
