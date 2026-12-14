import { CalendarCheck, Droplets, Factory, Timer, TrendingDown } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useParams } from "react-router-dom";
import { api } from "../api";
import { Card, ErrorBox, Loading, Note, useLoad } from "../components/ui";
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
      <h1 className="flex items-center gap-2 text-2xl font-bold text-green-900">
        <TrendingDown aria-hidden className="h-8 w-8" />
        {t("results.title")}
      </h1>

      {r.days_logged === 0 && <Note>{t("results.no_logs")}</Note>}

      <Stat icon={<Droplets className="h-8 w-8 text-sky-600" />} label={t("results.saved_week")} value={fmt(r.litres_saved_week)} unit={L} big />
      <Stat icon={<Droplets className="h-8 w-8 text-sky-600" />} label={t("results.saved_total")} value={fmt(r.litres_saved_total)} unit={L} />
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
        <Stat icon={<Factory className="h-8 w-8 text-stone-600" />} label={t("results.brine_avoided")} value={fmt(r.brine_avoided_total_l)} unit={L} />
      )}
    </div>
  );
}

function Stat({ icon, label, value, unit, sub, big }: { icon: React.ReactNode; label: string; value: string; unit?: string; sub?: string; big?: boolean }) {
  return (
    <Card className="flex items-center gap-4">
      <span aria-hidden className="shrink-0">{icon}</span>
      <div>
        <p className="text-base text-stone-600">{label}</p>
        <p className="text-stone-900">
          <span className={`font-extrabold ${big ? "text-4xl" : "text-3xl"}`}>{value}</span>
          {unit && <span className="ms-2 text-xl font-semibold">{unit}</span>}
        </p>
        {sub && <p className="text-base text-stone-600">{sub}</p>}
      </div>
    </Card>
  );
}
