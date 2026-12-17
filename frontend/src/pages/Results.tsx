import { CalendarCheck, Check, Coins, Timer } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useParams } from "react-router-dom";
import { api } from "../api";
import { SaltIcon, TankIcon, WaterIcon } from "../components/icons";
import { BigButton, Card, ErrorBox, Field, Loading, Note, NumInput, PageTitle, errorText, num, useLoad } from "../components/ui";
import { fmt } from "../i18n";

export default function Results() {
  const { token = "" } = useParams();
  const { t } = useTranslation();
  const { data, error, loading, reload } = useLoad(() => api.results(token), [token]);

  if (loading && !data) return <Loading />;
  if (error || !data) return <ErrorBox error={error} onRetry={reload} />;
  const r = data;
  const L = t("common.litres");

  return (
    <div className="space-y-4">
      <PageTitle icon={<TankIcon className="h-8 w-8" />}>{t("results.title")}</PageTitle>

      {r.days_logged === 0 && <Note>{t("results.no_logs")}</Note>}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Stat icon={<WaterIcon className="h-9 w-9" />} label={t("results.saved_week")} value={fmt(r.litres_saved_week)} unit={L} big />
        <Stat icon={<TankIcon className="h-9 w-9 text-sky-700" />} label={t("results.saved_total")} value={fmt(r.litres_saved_total)} unit={L} />
        {r.aed_saved_week !== null && r.aed_saved_total !== null && (
          <Stat
            icon={<Coins className="h-8 w-8 text-amber-600" />}
            label={t("results.money_week")}
            value={fmt(r.aed_saved_week, 1)}
            unit={t("results.dirhams")}
            sub={t("results.money_total", { n: fmt(r.aed_saved_total, 1) })}
          />
        )}
        <Stat
          icon={<CalendarCheck className="h-8 w-8 text-green-700" />}
          label={t("results.days_logged")}
          value={fmt(r.days_logged)}
          sub={t("results.of_days", { n: fmt(r.days_active) })}
        />
        {r.ro_hours_total !== null && (
          <Stat icon={<Timer className="h-8 w-8 text-stone-600" />} label={t("results.ro_hours")} value={fmt(r.ro_hours_total, 1)} />
        )}
        {r.brine_avoided_total_l !== null && (
          <Stat
            icon={<SaltIcon className="h-9 w-9 text-stone-600" />}
            label={t("results.brine_avoided")}
            value={fmt(r.brine_avoided_total_l)}
            unit={L}
          />
        )}
      </div>
      <PumpCost token={token} saved={r.pump_cost_aed_month} onSaved={reload} />
    </div>
  );
}

function PumpCost({ token, saved, onSaved }: { token: string; saved: number | null; onSaved: () => void }) {
  const { t } = useTranslation();
  const [value, setValue] = useState(saved === null ? "" : String(saved));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save() {
    const n = num(value);
    if (value.trim() !== "" && (n === null || n <= 0)) return setError(t("errors.number"));
    setBusy(true);
    setError(null);
    try {
      await api.setPumpCost(token, n);
      onSaved();
    } catch (e) {
      setError(errorText(e, t));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="max-w-2xl space-y-3">
      <Field label={t("results.pump_cost")} hint={t("results.pump_cost_hint")} optional>
        <NumInput value={value} onChange={(e) => setValue(e.target.value)} />
      </Field>
      {error && <Note kind="warn">{error}</Note>}
      <BigButton variant="secondary" onClick={save} disabled={busy}>
        <Check aria-hidden className="h-6 w-6" />
        {t(busy ? "common.saving" : "common.save")}
      </BigButton>
    </Card>
  );
}

function Stat({
  icon,
  label,
  value,
  unit,
  sub,
  big,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
  unit?: string;
  sub?: string;
  big?: boolean;
}) {
  return (
    <section
      className={`flex items-center gap-4 rounded-3xl p-5 shadow-sm sm:p-6 ${
        big ? "bg-green-800 text-white sm:col-span-2 lg:col-span-1" : "border border-stone-200 bg-white"
      }`}
    >
      <span aria-hidden className={`shrink-0 ${big ? "text-green-200" : ""}`}>
        {icon}
      </span>
      <div className="min-w-0">
        <p className={`text-base ${big ? "text-green-100" : "text-stone-600"}`}>{label}</p>
        <p>
          <span className={`font-semibold tracking-tight ${big ? "text-5xl" : "text-3xl"}`}>{value}</span>
          {unit && <span className="ms-2 text-lg font-medium">{unit}</span>}
        </p>
        {sub && <p className="text-base text-stone-600">{sub}</p>}
      </div>
    </section>
  );
}
