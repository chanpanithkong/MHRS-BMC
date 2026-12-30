import kmDict from "./locales/km.json";
import zhDict from "./locales/zh.json";

export type Locale = "en" | "km" | "zh";

const LOCALE_KEY = "emrs_admin_locale";

const DICTS: Record<Locale, Record<string, string>> = {
  en: {},
  km: kmDict as Record<string, string>,
  zh: zhDict as Record<string, string>,
};

let _hydrated = false;

export function markLocaleHydrated() {
  _hydrated = true;
}

export function getLocale(): Locale {
  if (typeof window === "undefined" || !_hydrated) return "en";
  const seg = window.location.pathname.split("/")[1];
  if (seg === "km" || seg === "zh" || seg === "en") return seg;
  const saved = localStorage.getItem(LOCALE_KEY) as Locale | null;
  return saved && DICTS[saved] ? saved : "en";
}

export function setLocale(locale: Locale) {
  if (typeof window === "undefined") return;
  localStorage.setItem(LOCALE_KEY, locale);
  document.cookie = `emrs_admin_locale=${locale}; path=/; samesite=lax`;
  const parts = window.location.pathname.split("/").filter(Boolean);
  if (parts.length > 0 && ["en", "km", "zh", "kh"].includes(parts[0])) {
    parts[0] = locale;
  } else {
    parts.unshift(locale);
  }
  window.location.href = "/" + parts.join("/") + window.location.search;
}

export function tr(key: string, locale?: Locale): string {
  const loc = locale || getLocale();
  if (loc === "en") return key;
  const dict = DICTS[loc] || {};
  const norm = key.trim().toUpperCase().replace(/\s+/g, "_");
  return dict[key] || dict[key.trim()] || dict[norm] || key;
}

export function tStatus(status: string, locale?: Locale): string {
  const label = status
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
  return tr(label, locale);
}
