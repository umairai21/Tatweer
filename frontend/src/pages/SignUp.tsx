import { Check, Copy, Droplets, LocateFixed, Loader2 } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { api, type IrrigationType } from "../api";
import { BigButton, Card, Choice, Field, Note, NumInput, errorText, inputCls, num } from "../components/ui";

// Default location: Liwa.
const LIWA = { lat: "23.13", lon: "53.79" };

export default function SignUp() {
  const { t, i18n } = useTranslation();
  const nav = useNavigate();

  const [f, setF] = useState({
    farm_name: "",
    contact_name: "",
    phone: "",
    lat: LIWA.lat,
    lon: LIWA.lon,
    palms: "",
    flow: "",
    spacing: "8",
    ro_output: "",
    baseline: "",
  });
  const [irrigation, setIrrigation] = useState<IrrigationType>("drip");
  const [hasRo, setHasRo] = useState<"yes" | "no">("no");
  const [unit, setUnit] = useState<"litres" | "minutes">("litres");
  const [consent, setConsent] = useState(false);
  const [geo, setGeo] = useState<"idle" | "busy" | "ok" | "fail">("idle");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value });

  function locate() {
    if (!navigator.geolocation) return setGeo("fail");
    setGeo("busy");
    navigator.geolocation.getCurrentPosition(
      (p) => {
        setF((cur) => ({ ...cur, lat: p.coords.latitude.toFixed(5), lon: p.coords.longitude.toFixed(5) }));
        setGeo("ok");
      },
      () => setGeo("fail"),
      { timeout: 15000 },
    );
  }

  const flow = num(f.flow);
  const minutesWithoutFlow = unit === "minutes" && !(flow && flow > 0);
  const palms = num(f.palms);
  const baseline = num(f.baseline);
  const lat = num(f.lat);
  const lon = num(f.lon);
  const valid =
    consent &&
    f.farm_name.trim() &&
    f.contact_name.trim() &&
    palms !== null && palms >= 1 && Number.isInteger(palms) &&
    baseline !== null && baseline > 0 &&
    lat !== null && Math.abs(lat) <= 90 &&
    lon !== null && Math.abs(lon) <= 180 &&
    !minutesWithoutFlow;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!valid) return;
    setBusy(true);
    setError(null);
    try {
      const farm = await api.createFarm({
        farm_name: f.farm_name.trim(),
        contact_name: f.contact_name.trim(),
        phone: f.phone.trim() || null,
        lat: lat!,
        lon: lon!,
        palms: palms!,
        irrigation_type: irrigation,
        flow_lpm: flow && flow > 0 ? flow : null,
        spacing_m: num(f.spacing) || 8,
        has_ro: hasRo === "yes",
        ro_output_lph: hasRo === "yes" ? num(f.ro_output) : null,
        baseline_value: baseline!,
        baseline_unit: unit,
        language: i18n.language === "ar" ? "ar" : "en",
        consent,
      });
      setToken(farm.token);
    } catch (err) {
      setError(errorText(err, t));
    } finally {
      setBusy(false);
    }
  }

  if (token) {
    const link = `${window.location.origin}/f/${token}`;
    return (
      <Card className="space-y-4">
        <h1 className="flex items-center gap-2 text-2xl font-bold text-green-900">
          <Check aria-hidden className="h-8 w-8" />
          {t("signup.done_title")}
        </h1>
        <p className="text-lg">{t("signup.save_link")}</p>
        <p dir="ltr" className="break-all rounded-xl bg-stone-100 p-3 font-mono text-base">{link}</p>
        <BigButton
          variant="secondary"
          onClick={() => navigator.clipboard?.writeText(link).then(() => setCopied(true))}
        >
          {copied ? <Check aria-hidden className="h-6 w-6" /> : <Copy aria-hidden className="h-6 w-6" />}
          {copied ? t("signup.copied") : t("signup.copy")}
        </BigButton>
        <BigButton onClick={() => nav(`/f/${token}`)}>
          <Droplets aria-hidden className="h-6 w-6" />
          {t("signup.go_today")}
        </BigButton>
      </Card>
    );
  }

  return (
    <form onSubmit={submit} className="space-y-5">
      <h1 className="text-2xl font-bold text-green-900">{t("signup.title")}</h1>

      <Card className="space-y-4">
        <Field label={t("signup.farm_name")}>
          <input className={inputCls} value={f.farm_name} onChange={set("farm_name")} maxLength={100} />
        </Field>
        <Field label={t("signup.contact_name")}>
          <input className={inputCls} value={f.contact_name} onChange={set("contact_name")} maxLength={100} />
        </Field>
        <Field label={t("signup.phone")} optional>
          <input className={inputCls} type="tel" dir="ltr" value={f.phone} onChange={set("phone")} maxLength={30} />
        </Field>
      </Card>

      <Card className="space-y-4">
        <p className="font-semibold">{t("signup.location")}</p>
        <BigButton variant="secondary" onClick={locate} disabled={geo === "busy"}>
          {geo === "busy" ? <Loader2 aria-hidden className="h-6 w-6 animate-spin" /> : <LocateFixed aria-hidden className="h-6 w-6" />}
          {geo === "busy" ? t("signup.locating") : t("signup.use_location")}
        </BigButton>
        {geo === "fail" && <Note kind="warn">{t("signup.location_failed")}</Note>}
        {geo === "ok" && <Note>{t("signup.location_ok")}</Note>}
        <div className="grid grid-cols-2 gap-3">
          <Field label={t("signup.lat")}>
            <NumInput value={f.lat} onChange={set("lat")} />
          </Field>
          <Field label={t("signup.lon")}>
            <NumInput value={f.lon} onChange={set("lon")} />
          </Field>
        </div>
      </Card>

      <Card className="space-y-4">
        <Field label={t("signup.palms")}>
          <NumInput inputMode="numeric" value={f.palms} onChange={set("palms")} />
        </Field>
        <div>
          <p className="mb-1 font-semibold">{t("signup.irrigation_type")}</p>
          <Choice
            value={irrigation}
            onChange={setIrrigation}
            options={(["drip", "bubbler", "flood"] as const).map((v) => ({ value: v, label: t(`signup.irrigation.${v}`) }))}
          />
        </div>
        <Field label={t("signup.flow")} hint={t("signup.flow_hint")} optional>
          <NumInput value={f.flow} onChange={set("flow")} />
        </Field>
        <Field label={t("signup.spacing")}>
          <NumInput value={f.spacing} onChange={set("spacing")} />
        </Field>
        <div>
          <p className="mb-1 font-semibold">{t("signup.has_ro")}</p>
          <Choice
            value={hasRo}
            onChange={setHasRo}
            options={[
              { value: "yes", label: t("common.yes") },
              { value: "no", label: t("common.no") },
            ]}
          />
        </div>
        {hasRo === "yes" && (
          <Field label={t("signup.ro_output")} hint={t("signup.ro_output_hint")} optional>
            <NumInput value={f.ro_output} onChange={set("ro_output")} />
          </Field>
        )}
      </Card>

      <Card className="space-y-3">
        <p className="font-semibold">{t("signup.baseline")}</p>
        <Choice
          value={unit}
          onChange={setUnit}
          options={[
            { value: "litres", label: t("signup.unit_litres") },
            { value: "minutes", label: t("signup.unit_minutes") },
          ]}
        />
        <NumInput value={f.baseline} onChange={set("baseline")} aria-label={t("signup.baseline")} />
        <p className="text-sm text-stone-600">{t("signup.baseline_hint")}</p>
        {minutesWithoutFlow && <Note kind="warn">{t("signup.minutes_need_flow")}</Note>}
      </Card>

      <label className="flex items-start gap-3 rounded-2xl border-2 border-stone-300 bg-white p-4 text-lg">
        <input
          type="checkbox"
          className="mt-1 h-7 w-7 shrink-0 accent-green-700"
          checked={consent}
          onChange={(e) => setConsent(e.target.checked)}
        />
        <span>{t("signup.consent")}</span>
      </label>

      {error && <Note kind="warn">{error}</Note>}
      <BigButton type="submit" disabled={!valid || busy}>
        {busy ? <Loader2 aria-hidden className="h-6 w-6 animate-spin" /> : <Check aria-hidden className="h-6 w-6" />}
        {busy ? t("common.saving") : t("signup.submit")}
      </BigButton>
    </form>
  );
}
