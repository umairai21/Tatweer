import { AlertTriangle, Info, Loader2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { ApiError } from "../api";
import { fmt } from "../i18n";

export function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <section className={`min-w-0 rounded-3xl border border-stone-200 bg-white p-5 shadow-sm sm:p-6 ${className}`}>{children}</section>;
}

/** Page heading with its icon. */
export function PageTitle({ icon, children }: { icon?: React.ReactNode; children: React.ReactNode }) {
  return (
    <h1 className="flex items-center gap-3 text-3xl font-semibold text-green-900 sm:text-4xl">
      {icon && <span className="grid h-13 w-13 shrink-0 place-items-center rounded-2xl bg-green-100 text-green-800">{icon}</span>}
      {children}
    </h1>
  );
}

const LOOKS = {
  primary: "bg-green-700 text-white hover:bg-green-800 disabled:bg-stone-200 disabled:text-stone-600",
  secondary: "border-2 border-green-700/40 bg-white text-green-800 hover:border-green-700 hover:bg-green-50 disabled:opacity-50",
  danger: "bg-red-700 text-white hover:bg-red-800 disabled:bg-stone-200 disabled:text-stone-600",
};

export const bigButtonCls = (variant: keyof typeof LOOKS, extra = "") =>
  `flex min-h-14 w-full items-center justify-center gap-2 rounded-2xl px-2 py-3 text-lg sm:text-xl font-semibold transition-colors ${LOOKS[variant]} ${extra}`;

export function BigButton({
  children,
  variant = "primary",
  className = "",
  ...rest
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: keyof typeof LOOKS }) {
  return (
    <button
      type="button"
      {...rest}
      className={bigButtonCls(variant, className)}
    >
      {children}
    </button>
  );
}

export function Field({
  label,
  hint,
  error,
  optional,
  children,
}: {
  label: string;
  hint?: string;
  error?: string; // translation key
  optional?: boolean;
  children: React.ReactNode;
}) {
  const { t } = useTranslation();
  return (
    <label className="block" data-invalid={error ? "" : undefined}>
      <span className="mb-1 block font-semibold">
        {label}
        {optional && <span className="ms-2 text-sm font-normal text-stone-500">({t("common.optional")})</span>}
      </span>
      {children}
      {error && <span role="alert" className="mt-1 block font-semibold text-red-700">{t(error)}</span>}
      {hint && <span className="mt-1 block text-sm text-stone-600">{hint}</span>}
    </label>
  );
}

export function Tick({ checked, onChange, children }: { checked: boolean; onChange: (v: boolean) => void; children: React.ReactNode }) {
  return (
    <label className="flex items-start gap-3 text-lg">
      <input
        type="checkbox"
        className="mt-1 h-7 w-7 shrink-0 accent-green-700"
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
      />
      <span>{children}</span>
    </label>
  );
}

export const inputCls =
  "w-full rounded-2xl border-2 border-stone-300 bg-white px-4 py-3 text-xl focus:border-green-700 focus:outline-none";

export function Choice<T extends string>({
  value,
  options,
  onChange,
}: {
  value: T;
  options: { value: T; label: string; icon?: React.ReactNode }[];
  onChange: (v: T) => void;
}) {
  return (
    <div className="flex gap-2" role="radiogroup">
      {options.map((o) => (
        <button
          key={o.value}
          type="button"
          role="radio"
          aria-checked={value === o.value}
          onClick={() => onChange(o.value)}
          className={`flex min-h-13 flex-1 flex-col items-center justify-center gap-1 rounded-2xl border-2 px-1 py-2 text-lg font-medium transition-colors ${
            value === o.value ? "border-green-700 bg-green-700 text-white" : "border-stone-300 bg-white text-stone-800 hover:border-green-600"
          }`}
        >
          {o.icon}
          {o.label}
        </button>
      ))}
    </div>
  );
}

export function Note({ kind = "info", children }: { kind?: "info" | "warn"; children: React.ReactNode }) {
  const warn = kind === "warn";
  return (
    <p
      className={`flex items-start gap-2 rounded-2xl px-4 py-3 text-base ${
        warn ? "bg-amber-100 text-amber-900" : "bg-sky-50 text-sky-900"
      }`}
    >
      {warn ? <AlertTriangle aria-hidden className="mt-0.5 h-5 w-5 shrink-0" /> : <Info aria-hidden className="mt-0.5 h-5 w-5 shrink-0" />}
      <span>{children}</span>
    </p>
  );
}

export function Loading() {
  const { t } = useTranslation();
  return (
    <p className="flex items-center justify-center gap-2 py-16 text-xl text-stone-600">
      <Loader2 aria-hidden className="h-7 w-7 animate-spin" />
      {t("common.loading")}
    </p>
  );
}

export function errorText(e: unknown, t: (k: string) => string): string {
  if (e instanceof ApiError) {
    if (e.status === 0) return t("common.error_network");
    if (e.status === 404) return t("common.not_found");
    if (e.status === 403) return t("errors.demo");
    if (e.status === 422) return t("errors.range");
    if (e.status === 429) return t("errors.busy");
    if (e.status >= 500) return t("errors.server");
  }
  return t("common.error_generic");
}

export function ErrorBox({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const { t } = useTranslation();
  return (
    <div className="space-y-3 py-8">
      <Note kind="warn">{errorText(error, t)}</Note>
      {onRetry && (
        <BigButton variant="secondary" onClick={onRetry}>
          {t("common.retry")}
        </BigButton>
      )}
    </div>
  );
}

/** Load data once (and on demand via reload). */
export function useLoad<T>(fn: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [loading, setLoading] = useState(true);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const run = useCallback(fn, deps);
  const reload = useCallback(() => {
    setLoading(true);
    setError(null);
    run()
      .then(setData)
      .catch(setError)
      .finally(() => setLoading(false));
  }, [run]);
  useEffect(reload, [reload]);
  return { data, error, loading, reload, setData };
}

/** Convert Arabic-Indic and Persian digits, which phone keyboards often type, to 0-9. */
export function asciiDigits(v: string): string {
  return v
    .replace(/[٠-٩]/g, (d) => String(d.charCodeAt(0) - 0x0660))
    .replace(/[۰-۹]/g, (d) => String(d.charCodeAt(0) - 0x06f0));
}

/** Parse a number input; empty string -> null. Accepts Arabic-Indic and Persian
 * digits and separators, which phone keyboards often type. A comma before groups
 * of three digits separates thousands ("1,000"); any other comma is a decimal ("4,5"). */
export function num(v: string): number | null {
  const s = asciiDigits(v.trim())
    .replace(/٫/g, ".")
    .replace(/[٬،]/g, ",");
  if (s === "") return null;
  const n = Number(/^[1-9]\d{0,2}(,\d{3})+(\.\d+)?$/.test(s) ? s.replace(/,/g, "") : s.replace(",", "."));
  return Number.isFinite(n) ? n : null;
}

/** A large number input that accepts any digits (see num()). When a separator was
 * typed, it shows how the number was read. */
export function NumInput(props: Omit<React.InputHTMLAttributes<HTMLInputElement>, "type" | "value"> & { value: string }) {
  const n = /[,٬،]/.test(props.value) ? num(props.value) : null;
  return (
    <>
      <input type="text" inputMode="decimal" autoComplete="off" dir="ltr" {...props} className={`${inputCls} text-start ${props.className ?? ""}`} />
      {n !== null && <span className="mt-1 block text-sm text-stone-600" dir="ltr">= {fmt(n, 3)}</span>}
    </>
  );
}

export function saveFile(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  URL.revokeObjectURL(url);
}
