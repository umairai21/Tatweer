import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import en from "./locales/en.json";
import ar from "./locales/ar.json";

export type Lang = "en" | "ar";
const KEY = "lang";

// Priority: ?lang=ar|en in the link (so the team can send Arabic links), then the
// last choice on this device, then the browser language.
const fromUrl = new URLSearchParams(window.location.search).get("lang");
const saved = fromUrl === "ar" || fromUrl === "en" ? fromUrl : localStorage.getItem(KEY);
const initial: Lang = saved === "ar" || saved === "en" ? saved : navigator.language.startsWith("ar") ? "ar" : "en";
localStorage.setItem(KEY, initial);

function applyDir(lang: string) {
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
}

i18n.use(initReactI18next).init({
  resources: { en: { translation: en }, ar: { translation: ar } },
  lng: initial,
  fallbackLng: "en",
  interpolation: { escapeValue: false },
});
applyDir(initial);

i18n.on("languageChanged", (lng) => {
  localStorage.setItem(KEY, lng);
  applyDir(lng);
});

/** Format a number for display. Western digits in both languages (see DECISIONS.md). */
export function fmt(n: number, maxFrac = 0): string {
  const locale = i18n.language === "ar" ? "ar-AE-u-nu-latn" : "en-US";
  return new Intl.NumberFormat(locale, { maximumFractionDigits: maxFrac }).format(n);
}

/** "2026-12-17" -> "17 Dec" */
export function fmtDate(iso: string): string {
  const locale = i18n.language === "ar" ? "ar-AE-u-nu-latn" : "en-GB";
  return new Date(iso + "T00:00:00").toLocaleDateString(locale, { day: "numeric", month: "short" });
}

export default i18n;
