"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { Building2, CalendarDays, Coffee, CreditCard, Lock, QrCode, ShieldCheck } from "lucide-react";
import { apiFetch, setTokens } from "@/lib/api";
import { useAuth } from "@/components/auth-provider";
import { LanguageSwitcher } from "@/components/language-switcher";
import { FieldLabel, Input } from "@/components/ui";
import { tr } from "@/lib/i18n";

const DEMO_ACCOUNTS = [
  { label: "HQ Admin", scope: "All Branches", email: "admin@mekongpavilion.com.kh" },
  { label: "Branch Manager", scope: "BKK1 Operations", email: "manager.pp@mekongpavilion.com.kh" },
  { label: "Receptionist", scope: "Front Desk", email: "reception.pp@mekongpavilion.com.kh" },
  { label: "Pantry Staff", scope: "Catering Queue", email: "pantry.pp@mekongpavilion.com.kh" },
  { label: "IT Support", scope: "AV & Tickets", email: "it.pp@mekongpavilion.com.kh" },
  { label: "Finance Officer", scope: "KHQR & Journal", email: "finance.pp@mekongpavilion.com.kh" },
];

const FEATURES = [
  { icon: CalendarDays, title: "Split-hall Redis locking & ghost release", text: "Mutual-exclusion locks across parent/child halls with 15-min no-show recovery." },
  { icon: Coffee, title: "Pantry prep queue & 30-min Telegram alerts", text: "Lead-time enforcement, dietary tracking and instant Table QR snack reorders." },
  { icon: QrCode, title: "In-room Table QR hub & live door signage", text: "Zero-login Guest Wi-Fi QR, 1-tap AV help tickets, Door Tablets and Lobby TVs." },
  { icon: CreditCard, title: "Dual-currency USD/KHR & Bakong KHQR", text: "Unified venue/catering invoices, two-person refund approvals and balanced journals." },
];

export default function LoginPage() {
  const router = useRouter();
  const { refreshUser } = useAuth();
  const [email, setEmail] = useState("admin@mekongpavilion.com.kh");
  const [password, setPassword] = useState("Admin@12345");
  const [totpCode, setTotpCode] = useState("");
  const [mfaStep, setMfaStep] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await apiFetch<any>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password, totp_code: mfaStep ? totpCode : undefined }),
      });
      if (res.mfa_required) {
        setMfaStep(true);
        return;
      }
      setTokens(res.access_token, res.refresh_token);
      await refreshUser();
      router.replace("/dashboard");
    } catch (err: any) {
      setError(err.message || "Sign in failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid min-h-screen bg-bg lg:grid-cols-[1.1fr_1fr]">
      {/* GMS Signature Deep-Emerald & Gold Branded Left Panel */}
      <aside className="relative hidden overflow-hidden bg-[linear-gradient(150deg,oklch(0.3_0.06_175),oklch(0.22_0.045_195))] p-12 text-white lg:flex lg:flex-col">
        <div aria-hidden className="absolute -top-24 -left-24 size-96 rounded-full bg-[oklch(0.6_0.12_165)] opacity-25 blur-3xl" />
        <div aria-hidden className="absolute -right-20 bottom-0 size-80 rounded-full bg-[oklch(0.75_0.13_80)] opacity-20 blur-3xl" />
        <div aria-hidden className="absolute inset-0 bg-[radial-gradient(circle_at_1px_1px,rgb(255_255_255/0.06)_1px,transparent_0)] [background-size:22px_22px]" />

        <div className="relative flex items-center gap-3">
          <span className="relative grid size-10 place-items-center rounded-xl bg-white/12 ring-1 ring-white/20 backdrop-blur">
            <Building2 className="size-5" />
            <span className="absolute -right-0.5 -bottom-0.5 size-3 rounded-full border-2 border-[oklch(0.28_0.055_180)] bg-[oklch(0.78_0.13_80)]" />
          </span>
          <div>
            <p className="font-semibold tracking-tight">Mekong Pavilion EMRS</p>
            <p className="text-xs text-white/65 khmer-safe">{tr("Staff Operations Console")}</p>
          </div>
        </div>

        <div className="relative mt-auto max-w-lg">
          <h2 className="text-3xl leading-tight font-semibold tracking-tight khmer-safe">
            {tr("Run split halls, pantry service, AV support and billing from one console.")}
          </h2>
          <ul className="mt-8 grid gap-5">
            {FEATURES.map((f) => (
              <li key={f.title} className="flex gap-3">
                <span className="grid size-9 shrink-0 place-items-center rounded-lg bg-white/10 ring-1 ring-white/15">
                  <f.icon className="size-4" />
                </span>
                <span>
                  <span className="block text-sm font-medium khmer-safe">{tr(f.title)}</span>
                  <span className="block text-xs text-white/65 khmer-safe mt-0.5">{tr(f.text)}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>
        <p className="relative mt-12 text-xs text-white/45 khmer-safe">
          {tr("Single-brand multi-branch venue reservation platform")} • ICTBMC-EMRS-SRS-2026-001
        </p>
      </aside>

      {/* Right Sign-In Column */}
      <main className="flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-sm">
          <div className="mb-6 flex items-center justify-between">
            <div className="flex items-center gap-2 lg:hidden">
              <div className="w-8 h-8 rounded-xl bg-primary text-primary-fg flex items-center justify-center font-bold text-xs">MP</div>
              <span className="text-sm font-semibold text-text">Mekong Pavilion</span>
            </div>
            <div className="ml-auto">
              <LanguageSwitcher />
            </div>
          </div>

          <h1 className="text-2xl font-semibold tracking-tight text-text khmer-safe">{tr("Sign in to your account")}</h1>
          <p className="mt-1 mb-6 text-xs text-text-muted khmer-safe">{tr("Single-brand multi-branch venue reservation platform")}</p>

          <form onSubmit={handleSubmit} className="space-y-4">
            {error && (
              <div className="rounded-xl border border-danger/25 bg-danger-soft px-3.5 py-2.5 text-xs text-danger">
                {error}
              </div>
            )}

            <div>
              <FieldLabel>Email Address</FieldLabel>
              <Input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Staff email" className="h-10" />
            </div>

            <div>
              <FieldLabel>Password</FieldLabel>
              <Input type="password" required value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password" className="h-10" />
            </div>

            {mfaStep && (
              <div>
                <FieldLabel>Authenticator Code (2FA)</FieldLabel>
                <Input
                  value={totpCode}
                  onChange={(e) => setTotpCode(e.target.value)}
                  placeholder="Enter 6-digit code"
                  maxLength={6}
                  className="h-10 font-mono tracking-widest"
                  required
                />
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full h-10 rounded-xl bg-primary text-primary-fg text-xs font-semibold flex items-center justify-center gap-2 hover:opacity-95 disabled:opacity-50 cursor-pointer shadow-xs"
            >
              {mfaStep ? <ShieldCheck className="w-4 h-4" /> : <Lock className="w-4 h-4" />}
              {loading ? tr("Signing in...") : tr("Sign In")}
            </button>
          </form>

          <div className="mt-6 border-t border-border pt-4">
            <p className="mb-2.5 text-[11px] font-semibold tracking-wider text-text-muted uppercase khmer-safe">
              {tr("Demo Accounts (Password: Admin@12345)")}
            </p>
            <div className="grid grid-cols-2 gap-1.5">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.email}
                  type="button"
                  onClick={() => { setEmail(acc.email); setPassword("Admin@12345"); }}
                  className={`cursor-pointer rounded-xl border px-2.5 py-1.5 text-left transition-colors ${
                    email === acc.email
                      ? "border-primary/40 bg-accent text-primary"
                      : "border-border bg-card text-text hover:bg-card-muted/60"
                  }`}
                >
                  <div className="text-xs font-medium truncate">{acc.label}</div>
                  <div className="text-[10px] text-text-muted truncate">{acc.scope}</div>
                </button>
              ))}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
