import { Check, Copy, Loader2 } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import { api, type IrrigationType } from "../api";
import { WhatsAppButton } from "../components/AdviceActions";
import FarmDetails, { detailErrors, emptyDetails, toContact } from "../components/FarmDetails";
import { BubblerIcon, DripIcon, FloodIcon, WaterIcon } from "../components/icons";
import { BigButton, Card, Choice, Field, Note, NumInput, PageTitle, Tick, errorText, num } from "../components/ui";
import { fmt } from "../i18n";

// Litres per palm per day. Outside this range we ask the farmer to check the number.
const USUAL_RANGE = [20, 1000];
const MAX_LITRES = 5000; // same limit as the API
const IRRIGATION = { drip: DripIcon, bubbler: BubblerIcon, flood: FloodIcon };

export default function SignUp() {
  const { t, i18n } = useTranslation();
  const nav = useNavigate();

  const [details, setDetails] = useState(emptyDetails);
  const [f, setF] = useState({ palms: "", flow: "", spacing: "8", ro_output: "", baseline: "" });
  const [irrigation, setIrrigation] = useState<IrrigationType>("drip");
  const [hasRo, setHasRo] = useState<"yes" | "no">("no");
  const [unit, setUnit] = useState<"litres" | "minutes">("litres");
  const [unusualOk, setUnusualOk] = useState(false);
  const [consent, setConsent] = useState(false);
  const [consentTransfer, setConsentTransfer] = useState(false);
  const [tried, setTried] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value });

  const [palms, flow, spacing, roOutput, baseline] = [f.palms, f.flow, f.spacing, f.ro_output, f.baseline].map(num);
  const usual = baseline !== null && unit === "minutes" ? (flow ? baseline * flow : null) : baseline;
  const unusual = usual !== null && usual > 0 && usual <= MAX_LITRES && (usual < USUAL_RANGE[0] || usual > USUAL_RANGE[1]);

  /** An empty optional field is fine; anything typed must be a number in range. */
  const optionalBad = (text: string, n: number | null, max: number) => text.trim() !== "" && (n === null || n <= 0 || n > max);

  const errors: Record<string, string | undefined> = {
    ...detailErrors(details),
    palms: palms === null || !Number.isInteger(palms) || palms < 1 || palms > 100_000 ? "errors.palms" : undefined,
    flow: optionalBad(f.flow, flow, 1000) ? "errors.number" : unit === "minutes" && !flow ? "signup.minutes_need_flow" : undefined,
    spacing: spacing === null || spacing < 1 || spacing > 30 ? "errors.spacing" : undefined,
    ro_output: hasRo === "yes" && optionalBad(f.ro_output, roOutput, 1_000_000) ? "errors.number" : undefined,
    baseline:
      baseline === null || baseline <= 0
        ? "errors.number"
        : usual !== null && usual > MAX_LITRES
          ? "errors.baseline_high"
          : unusual && !unusualOk
            ? "errors.unusual"
            : undefined,
    consent: consent && consentTransfer ? undefined : "errors.consent",
  };
  const shown = tried ? errors : {};

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setTried(true);
    setError(null);
    if (Object.values(errors).some(Boolean)) {
      setError(t("errors.check"));
      // Wait for the messages to render, then bring the first one into view.
      setTimeout(() => document.querySelector("[data-invalid]")?.scrollIntoView({ block: "center" }));
      return;
    }
    setBusy(true);
    try {
      const farm = await api.createFarm({
        ...toContact(details),
        palms: palms!,
        irrigation_type: irrigation,
        flow_lpm: flow,
        spacing_m: spacing!,
        has_ro: hasRo === "yes",
        ro_output_lph: hasRo === "yes" ? roOutput : null,
        baseline_value: baseline!,
        baseline_unit: unit,
        language: i18n.language === "ar" ? "ar" : "en",
        consent,
        consent_transfer: consentTransfer,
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
      <Card className="mx-auto max-w-2xl space-y-4">
        <PageTitle icon={<Check aria-hidden className="h-8 w-8" />}>{t("signup.done_title")}</PageTitle>
        <p className="text-lg">{t("signup.save_link")}</p>
        <p dir="ltr" className="break-all rounded-2xl bg-stone-100 p-4 font-mono text-base">
          {link}
        </p>
        <BigButton variant="secondary" onClick={() => navigator.clipboard?.writeText(link).then(() => setCopied(true))}>
          {copied ? <Check aria-hidden className="h-6 w-6" /> : <Copy aria-hidden className="h-6 w-6" />}
          {copied ? t("signup.copied") : t("signup.copy")}
        </BigButton>
        <WhatsAppButton text={`${details.farm_name.trim()}\n${link}`} label={t("signup.whatsapp")} />
        <BigButton onClick={() => nav(`/f/${token}`)}>
          <WaterIcon />
          {t("signup.go_today")}
        </BigButton>
      </Card>
    );
  }

  return (
    <form onSubmit={submit} className="space-y-5" noValidate>
      <PageTitle>{t("signup.title")}</PageTitle>

      <div className="grid gap-5 lg:grid-cols-2 lg:items-start">
        <div className="space-y-5">
          <FarmDetails value={details} onChange={setDetails} errors={shown} />
        </div>

        <div className="space-y-5">
          <Card className="space-y-4">
            <Field label={t("signup.palms")} error={shown.palms}>
              <NumInput inputMode="numeric" value={f.palms} onChange={set("palms")} />
            </Field>
            <div>
              <p className="mb-1 font-semibold">{t("signup.irrigation_type")}</p>
              <Choice
                value={irrigation}
                onChange={setIrrigation}
                options={(["drip", "bubbler", "flood"] as const).map((v) => {
                  const Icon = IRRIGATION[v];
                  return { value: v, label: t(`signup.irrigation.${v}`), icon: <Icon className="h-8 w-8" /> };
                })}
              />
            </div>
            <Field label={t("signup.flow")} hint={t("signup.flow_hint")} error={shown.flow} optional>
              <NumInput value={f.flow} onChange={set("flow")} />
            </Field>
            <Field label={t("signup.spacing")} error={shown.spacing}>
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
              <Field label={t("signup.ro_output")} hint={t("signup.ro_output_hint")} error={shown.ro_output} optional>
                <NumInput value={f.ro_output} onChange={set("ro_output")} />
              </Field>
            )}
          </Card>

          <Card className="space-y-3">
            <Choice
              value={unit}
              onChange={setUnit}
              options={[
                { value: "litres", label: t("signup.unit_litres") },
                { value: "minutes", label: t("signup.unit_minutes") },
              ]}
            />
            <Field label={t("signup.baseline")} hint={t("signup.baseline_hint")} error={shown.baseline}>
              <NumInput
                value={f.baseline}
                onChange={(e) => {
                  setUnusualOk(false);
                  set("baseline")(e);
                }}
              />
            </Field>
            {unusual && (
              <Tick checked={unusualOk} onChange={setUnusualOk}>
                {t("signup.unusual_confirm", { n: fmt(usual, 1) })}
              </Tick>
            )}
          </Card>

          <Card className="space-y-4">
            <Tick checked={consent} onChange={setConsent}>
              {t("signup.consent")}
            </Tick>
            <Tick checked={consentTransfer} onChange={setConsentTransfer}>
              {t("signup.consent_transfer")}
            </Tick>
            <p>
              <Link to="/privacy" target="_blank" className="font-semibold text-green-800 underline">
                {t("signup.read_privacy")}
              </Link>
            </p>
            {shown.consent && (
              <div data-invalid>
                <Note kind="warn">{t(shown.consent)}</Note>
              </div>
            )}
          </Card>

          {error && <Note kind="warn">{error}</Note>}
          <BigButton type="submit" disabled={busy}>
            {busy ? <Loader2 aria-hidden className="h-6 w-6 animate-spin" /> : <Check aria-hidden className="h-6 w-6" />}
            {busy ? t("common.saving") : t("signup.submit")}
          </BigButton>
        </div>
      </div>
    </form>
  );
}
