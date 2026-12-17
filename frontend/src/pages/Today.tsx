import { CheckCircle2, Loader2, Timer, Wind } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import { api, type Today as TodayData } from "../api";
import { ListenButton, WhatsAppButton } from "../components/AdviceActions";
import { PalmGauge } from "../components/Scene";
import { SaltIcon } from "../components/icons";
import { BigButton, Card, Choice, ErrorBox, Loading, Note, NumInput, errorText, num, useLoad } from "../components/ui";
import { fmt, fmtDate } from "../i18n";

export default function Today() {
  const { token = "" } = useParams();
  const { t } = useTranslation();
  const { data, error, loading, reload, setData } = useLoad(() => api.today(token), [token]);

  if (loading && !data) return <Loading />;
  if (error || !data) return <ErrorBox error={error} onRetry={reload} />;

  const d = data;
  const notes = d.notes.filter((n) => t(`notes.${n}`, { defaultValue: "" }));
  const warnNotes = new Set(["weather_last_good", "weather_monthly_average", "ro_ineffective", "ro_limited", "above_baseline"]);
  const minutes = d.minutes_per_palm !== null && t("today.pump_minutes", { n: fmt(d.minutes_per_palm) });
  const total = t("today.farm_total", { n: fmt(d.farm_total_litres) });
  const mix =
    d.ro_percent !== null &&
    (d.ro_percent > 0
      ? t("today.mix", { ro: fmt(d.ro_percent), well: fmt(d.well_percent ?? 0) })
      : t("today.ro_not_needed"));
  // Read aloud and shared. It must never contain the private farm link.
  const advice = [`${fmt(d.litres_per_palm)} ${t("today.litres_per_palm")}`, minutes, total, mix].filter(Boolean);

  const comparison = t("today.comparison", { usual: fmt(d.baseline_litres_per_palm), advice: fmt(d.litres_per_palm) });

  return (
    <div className="grid gap-4 lg:grid-cols-5 lg:items-start lg:gap-6">
      <section className="overflow-hidden rounded-3xl border border-stone-200 bg-white shadow-sm sm:grid sm:grid-cols-2 lg:col-span-3">
        <div className="flex flex-col justify-center p-5 text-center sm:p-7 sm:text-start">
          <h1 className="text-2xl font-semibold text-green-900">{t("today.title")}</h1>
          <p className="text-base text-stone-600">{fmtDate(d.date)}</p>
          <p className="mt-3 text-7xl leading-none font-semibold tracking-tight text-green-800 lg:text-8xl">{fmt(d.litres_per_palm)}</p>
          <p className="mt-2 text-xl font-medium">{t("today.litres_per_palm")}</p>
          {minutes && (
            <p className="mt-4 flex items-center justify-center gap-2 text-lg sm:justify-start">
              <Timer aria-hidden className="h-6 w-6 shrink-0 text-sky-700" />
              {minutes}
            </p>
          )}
          <p className="mt-1 text-lg text-stone-700">{total}</p>
        </div>
        <div className="h-64 sm:h-full sm:min-h-96">
          <PalmGauge
            advice={d.litres_per_palm}
            usual={d.baseline_litres_per_palm}
            adviceLabel={`${fmt(d.litres_per_palm)} ${t("common.l")}`}
            usualLabel={`${fmt(d.baseline_litres_per_palm)} ${t("common.l")}`}
            label={comparison}
          />
        </div>
        <p className="border-t border-stone-200 bg-stone-50 px-5 py-3 text-center text-base text-stone-700 sm:col-span-2">{comparison}</p>
      </section>

      <div className="space-y-4 lg:col-span-2">
        <DoneBox token={token} today={d} onLogged={(l) => setData({ ...d, logged_litres_per_palm: l })} />

        {mix && (
          <Card className="space-y-3">
            <p className="flex items-center gap-3 text-lg font-medium">
              <SaltIcon className="h-8 w-8 text-sky-700" />
              {mix}
            </p>
            {d.ro_percent! > 0 && (
              <div aria-hidden className="flex h-3 gap-1 overflow-hidden rounded-full">
                <span className="bg-sky-600" style={{ width: `${d.ro_percent}%` }} />
                <span className="flex-1 bg-amber-500" />
              </div>
            )}
          </Card>
        )}

        <div className="grid grid-cols-2 gap-3">
          <ListenButton text={advice.join(". ")} />
          <WhatsAppButton
            label="WhatsApp"
            text={[`${t("today.title")} (${fmtDate(d.date)})`, ...advice, t("today.guidance")].join("\n")}
          />
        </div>

        {d.reasons.length > 0 && (
          <p className="flex items-center gap-2 px-1 text-lg">
            <Wind aria-hidden className="h-6 w-6 shrink-0 text-stone-600" />
            {d.reasons.map((r) => t(`reasons.${r}`)).join(" · ")}
          </p>
        )}

        {notes.map((n) =>
          n === "no_ec_reading" ? (
            <Note key={n}>
              <Link to={`/f/${token}/salinity`} className="underline">
                {t(`notes.${n}`)}
              </Link>
            </Note>
          ) : (
            <Note key={n} kind={warnNotes.has(n) ? "warn" : "info"}>
              {t(`notes.${n}`)}
            </Note>
          ),
        )}

        <p className="px-1 text-base text-stone-600">{t("today.guidance")}</p>
      </div>
    </div>
  );
}

function DoneBox({ token, today, onLogged }: { token: string; today: TodayData; onLogged: (l: number) => void }) {
  const { t } = useTranslation();
  const hasFlow = today.minutes_per_palm !== null;
  const [open, setOpen] = useState(false);
  const [unit, setUnit] = useState<"litres" | "minutes">("litres");
  const [value, setValue] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function start() {
    const base = today.logged_litres_per_palm ?? today.litres_per_palm;
    setUnit("litres");
    setValue(String(Math.round(base)));
    setError(null);
    setOpen(true);
  }

  function changeUnit(u: "litres" | "minutes") {
    setUnit(u);
    // Re-fill with the advice in the chosen unit.
    setValue(String(Math.round(u === "minutes" ? today.minutes_per_palm ?? 0 : today.litres_per_palm)));
  }

  async function save() {
    const n = num(value);
    if (n === null || n < 0) return setError(t("errors.number"));
    setBusy(true);
    setError(null);
    try {
      const r = await api.logDone(
        token,
        unit === "minutes" ? { actual_minutes_per_palm: n } : { actual_litres_per_palm: n },
      );
      onLogged(r.actual_litres_per_palm);
      setOpen(false);
    } catch (e) {
      setError(errorText(e, t));
    } finally {
      setBusy(false);
    }
  }

  if (!open && today.logged_litres_per_palm !== null) {
    return (
      <Card className="space-y-3 border-green-300 bg-green-50">
        <p className="flex items-center gap-2 text-xl font-semibold text-green-900">
          <CheckCircle2 aria-hidden className="h-8 w-8 shrink-0" />
          {t("today.logged", { n: fmt(today.logged_litres_per_palm) })}
        </p>
        <BigButton variant="secondary" onClick={start}>
          {t("today.change")}
        </BigButton>
      </Card>
    );
  }

  if (!open) {
    return (
      <BigButton onClick={start} className="min-h-20 text-2xl">
        <CheckCircle2 aria-hidden className="h-8 w-8" />
        {t("today.done")}
      </BigButton>
    );
  }

  return (
    <Card className="space-y-3">
      <p className="text-xl font-semibold">{t("today.done_question")}</p>
      {hasFlow && (
        <Choice
          value={unit}
          onChange={changeUnit}
          options={[
            { value: "litres", label: t("signup.unit_litres") },
            { value: "minutes", label: t("signup.unit_minutes") },
          ]}
        />
      )}
      <NumInput value={value} onChange={(e) => setValue(e.target.value)} aria-label={t("today.done_question")} />
      {error && <Note kind="warn">{error}</Note>}
      <BigButton onClick={save} disabled={busy}>
        {busy ? <Loader2 aria-hidden className="h-6 w-6 animate-spin" /> : <CheckCircle2 aria-hidden className="h-6 w-6" />}
        {busy ? t("common.saving") : t("common.save")}
      </BigButton>
      <BigButton variant="secondary" onClick={() => setOpen(false)} disabled={busy}>
        {t("common.cancel")}
      </BigButton>
    </Card>
  );
}
