import { AlertTriangle, Info, Loader2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { ApiError } from "../api";

export function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <section className={`rounded-2xl border border-stone-200 bg-white p-5 shadow-sm ${className}`}>{children}</section>;
}

export function BigButton({
  children,
  variant = "primary",
  className = "",
  ...rest
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" }) {
  const look =
    variant === "primary"
      ? "bg-green-700 text-white hover:bg-green-800 disabled:bg-stone-400"
      : "border-2 border-green-700 bg-white text-green-800 hover:bg-green-50 disabled:opacity-50";
  return (
    <button
      type="button"
      {...rest}
      className={`flex min-h-14 w-full items-center justify-center gap-2 rounded-xl px-5 py-3 text-xl font-bold ${look} ${className}`}
    >
      {children}
    </button>
  );
}

export function Field({
  label,
  hint,
  optional,
  children,
}: {
  label: string;
  hint?: string;
  optional?: boolean;
  children: React.ReactNode;
}) {
  const { t } = useTranslation();
  return (
    <label className="block">
      <span className="mb-1 block font-semibold">
        {label}
        {optional && <span className="ms-2 text-sm font-normal text-stone-500">({t("common.optional")})</span>}
      </span>
      {children}
      {hint && <span className="mt-1 block text-sm text-stone-600">{hint}</span>}
    </label>
  );
}

export const inputCls =
  "w-full rounded-xl border-2 border-stone-300 bg-white px-4 py-3 text-xl focus:border-green-700 focus:outline-none";

export function Choice<T extends string>({
  value,
  options,
  onChange,
}: {
  value: T;
  options: { value: T; label: string }[];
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
          className={`min-h-12 flex-1 rounded-xl border-2 px-3 py-2 text-lg font-semibold ${
            value === o.value ? "border-green-700 bg-green-700 text-white" : "border-stone-300 bg-white text-stone-800"
          }`}
        >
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
      className={`flex items-start gap-2 rounded-xl p-3 text-base ${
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

/** Parse a number input; empty string -> null. Accepts Arabic-Indic and Persian
 * digits and the Arabic decimal separator, which phone keyboards often type. */
export function num(v: string): number | null {
  const s = v
    .trim()
    .replace(/[٠-٩]/g, (d) => String(d.charCodeAt(0) - 0x0660))
    .replace(/[۰-۹]/g, (d) => String(d.charCodeAt(0) - 0x06f0))
    .replace(/[٫,]/g, ".");
  if (s === "") return null;
  const n = Number(s);
  return Number.isFinite(n) ? n : null;
}

/** A large number input that accepts any digits (see num()). */
export function NumInput(props: Omit<React.InputHTMLAttributes<HTMLInputElement>, "type">) {
  return <input type="text" inputMode="decimal" autoComplete="off" dir="ltr" {...props} className={`${inputCls} text-start ${props.className ?? ""}`} />;
}
