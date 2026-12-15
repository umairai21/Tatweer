import { CheckCircle2, FlaskConical, Loader2 } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useParams } from "react-router-dom";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, type Reading } from "../api";
import { BigButton, Card, Choice, ErrorBox, Field, Loading, Note, NumInput, errorText, num, useLoad } from "../components/ui";
import { fmt } from "../i18n";

// Single series: one validated hue (passes contrast vs white), text stays in text inks.
const LINE = "#0369a1";
const INK_MUTED = "#57534e";
const GRID = "#e7e5e4";

export default function Salinity() {
  const { token = "" } = useParams();
  const { t } = useTranslation();
  const { data, error, loading, reload } = useLoad(() => api.readings(token), [token]);
  const [form, setForm] = useState({ well: "", ro: "", brine: "" });
  const [unit, setUnit] = useState<"dS/m" | "µS/cm">("dS/m");
  const [tried, setTried] = useState(false);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);

  const toDs = (v: string) => {
    const n = num(v);
    return n !== null && unit === "µS/cm" ? n / 1000 : n;
  };
  const values = { well: toDs(form.well), ro: toDs(form.ro), brine: toDs(form.brine) };
  const problem = (k: keyof typeof form, max: number) => {
    const n = values[k];
    if (k !== "well" && form[k].trim() === "") return undefined;
    if (n === null || n < 0 || (k === "well" && n === 0)) return "errors.number";
    if (n > max) return unit === "dS/m" ? "errors.ec_unit" : "errors.number";
  };
  // Limits match backend/app/schemas.py.
  const errors = { well: problem("well", 100), ro: problem("ro", 100), brine: problem("brine", 200) };
  const shown: Partial<typeof errors> = tried ? errors : {};

  async function save() {
    setTried(true);
    setMsg(null);
    if (Object.values(errors).some(Boolean)) return;
    setBusy(true);
    try {
      await api.addReading(token, { ec_well: values.well!, ec_ro: values.ro, ec_brine: values.brine });
      setForm({ well: "", ro: "", brine: "" });
      setTried(false);
      setMsg({ ok: true, text: t("salinity.saved") });
      reload();
    } catch (e) {
      setMsg({ ok: false, text: errorText(e, t) });
    } finally {
      setBusy(false);
    }
  }

  if (loading && !data) return <Loading />;
  if (error || !data) return <ErrorBox error={error} onRetry={reload} />;

  return (
    <div className="space-y-4">
      <h1 className="flex items-center gap-2 text-2xl font-bold text-green-900">
        <FlaskConical aria-hidden className="h-8 w-8" />
        {t("salinity.title")}
      </h1>

      {data.ec_warning && <Note kind="warn">{t("salinity.warning")}</Note>}

      <Card className="space-y-4">
        <p className="text-lg">{t("salinity.intro")}</p>
        <Choice value={unit} onChange={setUnit} options={(["dS/m", "µS/cm"] as const).map((v) => ({ value: v, label: v }))} />
        <Field label={t("salinity.ec_well")} error={shown.well}>
          <NumInput value={form.well} onChange={(e) => setForm({ ...form, well: e.target.value })} />
        </Field>
        <Field label={t("salinity.ec_ro")} error={shown.ro} optional>
          <NumInput value={form.ro} onChange={(e) => setForm({ ...form, ro: e.target.value })} />
        </Field>
        <Field label={t("salinity.ec_brine")} error={shown.brine} optional>
          <NumInput value={form.brine} onChange={(e) => setForm({ ...form, brine: e.target.value })} />
        </Field>
        {msg && <Note kind={msg.ok ? "info" : "warn"}>{msg.text}</Note>}
        <BigButton onClick={save} disabled={busy}>
          {busy ? <Loader2 aria-hidden className="h-6 w-6 animate-spin" /> : <CheckCircle2 aria-hidden className="h-6 w-6" />}
          {busy ? t("common.saving") : t("common.save")}
        </BigButton>
      </Card>

      <Card>
        <h2 className="mb-3 text-xl font-bold">{t("salinity.chart_title")}</h2>
        {data.readings.length === 0 ? (
          <p className="text-stone-600">{t("salinity.no_readings")}</p>
        ) : (
          <>
            <EcChart readings={data.readings} axisLabel={t("salinity.chart_axis")} />
            <ReadingsTable readings={data.readings} />
          </>
        )}
      </Card>
    </div>
  );
}

function shortDate(iso: string, lang: string) {
  const locale = lang === "ar" ? "ar-AE-u-nu-latn" : "en-GB";
  return new Date(iso + "T00:00:00").toLocaleDateString(locale, { day: "numeric", month: "short" });
}

function EcChart({ readings, axisLabel }: { readings: Reading[]; axisLabel: string }) {
  const { i18n } = useTranslation();
  const rows = readings.map((r) => ({ label: shortDate(r.date, i18n.language), ec: r.ec_well }));
  return (
    // Time reads left-to-right in both languages (see DECISIONS.md).
    <div dir="ltr" className="h-56 w-full" role="img" aria-label={axisLabel}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={rows} margin={{ top: 8, right: 12, bottom: 4, left: 0 }}>
          <CartesianGrid stroke={GRID} vertical={false} />
          <XAxis dataKey="label" tick={{ fill: INK_MUTED, fontSize: 13 }} tickLine={false} axisLine={{ stroke: GRID }} />
          <YAxis
            width={40}
            tick={{ fill: INK_MUTED, fontSize: 13 }}
            tickLine={false}
            axisLine={false}
            domain={["auto", "auto"]}
          />
          <Tooltip
            cursor={{ stroke: INK_MUTED, strokeWidth: 1 }}
            content={({ active, payload, label }) =>
              active && payload?.length ? (
                <div className="rounded-lg border border-stone-200 bg-white px-3 py-2 shadow">
                  <p className="text-lg font-bold text-stone-900">{fmt(Number(payload[0].value), 2)} dS/m</p>
                  <p className="text-sm text-stone-600">{label}</p>
                </div>
              ) : null
            }
          />
          <Line
            type="monotone"
            dataKey="ec"
            stroke={LINE}
            strokeWidth={2}
            dot={{ r: 4, fill: LINE, stroke: "#fff", strokeWidth: 2 }}
            activeDot={{ r: 6, fill: LINE, stroke: "#fff", strokeWidth: 2 }}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

function ReadingsTable({ readings }: { readings: Reading[] }) {
  const { t, i18n } = useTranslation();
  return (
    <table className="mt-4 w-full text-start text-base">
      <thead>
        <tr className="border-b border-stone-200 text-stone-600">
          <th className="py-1 pe-3 text-start align-bottom font-semibold">&nbsp;</th>
          <th className="py-1 pe-3 text-start align-bottom font-semibold">{t("salinity.ec_well")} (dS/m)</th>
          <th className="py-1 pe-3 text-start align-bottom font-semibold">{t("salinity.ec_ro")} (dS/m)</th>
        </tr>
      </thead>
      <tbody>
        {[...readings].reverse().map((r) => (
          <tr key={r.date} className="border-b border-stone-100">
            <td className="py-2 pe-3 whitespace-nowrap">{shortDate(r.date, i18n.language)}</td>
            <td className="py-2 pe-3 font-semibold" dir="ltr">{fmt(r.ec_well, 2)}</td>
            <td className="py-2" dir="ltr">{r.ec_ro === null ? "–" : fmt(r.ec_ro, 2)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
