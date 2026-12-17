import { Loader2, LocateFixed, MapPin } from "lucide-react";
import { Suspense, lazy, useState } from "react";
import { useTranslation } from "react-i18next";
import type { FarmContact } from "../api";
import { BigButton, Card, Field, Loading, Note, NumInput, inputCls, num } from "./ui";

// The map library loads only when the farmer opens the map.
const MapPicker = lazy(() => import("./MapPicker"));

// Default location: central Liwa.
const LIWA = { lat: "23.13", lon: "53.79" };

export const emptyDetails = { farm_name: "", contact_name: "", phone: "", ...LIWA };
export type Details = typeof emptyDetails;
type Errors = Partial<Record<keyof Details, string>>;

/** Translation keys for anything that needs fixing. Limits match backend/app/schemas.py. */
export function detailErrors(d: Details): Errors {
  const e: Errors = {};
  const [lat, lon] = [num(d.lat), num(d.lon)];
  if (!d.farm_name.trim()) e.farm_name = "errors.required";
  if (!d.contact_name.trim()) e.contact_name = "errors.required";
  if (d.phone.trim() && !/^\+?[0-9 ()-]{6,30}$/.test(d.phone.trim())) e.phone = "errors.phone";
  if (lat === null || lat < 22.5 || lat > 26.5) e.lat = "errors.lat";
  if (lon === null || lon < 51 || lon > 56.6) e.lon = "errors.lon";
  return e;
}

export function toContact(d: Details): FarmContact {
  return {
    farm_name: d.farm_name.trim(),
    contact_name: d.contact_name.trim(),
    phone: d.phone.trim() || null,
    lat: num(d.lat)!,
    lon: num(d.lon)!,
  };
}

/** Name, phone and location. Used at sign-up and when correcting stored details. */
export default function FarmDetails({
  value,
  onChange,
  errors,
}: {
  value: Details;
  onChange: (d: Details) => void;
  errors: Errors;
}) {
  const { t } = useTranslation();
  const [geo, setGeo] = useState<"idle" | "busy" | "ok" | "fail">("idle");
  const [mapOpen, setMapOpen] = useState(false);
  const [lat, lon] = [num(value.lat), num(value.lon)];
  const set = (k: keyof Details) => (e: React.ChangeEvent<HTMLInputElement>) => onChange({ ...value, [k]: e.target.value });
  const isDefault = value.lat === LIWA.lat && value.lon === LIWA.lon;

  function locate() {
    if (!navigator.geolocation) return setGeo("fail");
    setGeo("busy");
    navigator.geolocation.getCurrentPosition(
      (p) => {
        onChange({ ...value, lat: p.coords.latitude.toFixed(2), lon: p.coords.longitude.toFixed(2) });
        setGeo("ok");
      },
      () => setGeo("fail"),
      { timeout: 15000 },
    );
  }

  return (
    <>
      <Card className="space-y-4">
        <Field label={t("signup.farm_name")} error={errors.farm_name}>
          <input className={inputCls} value={value.farm_name} onChange={set("farm_name")} maxLength={100} />
        </Field>
        <Field label={t("signup.contact_name")} error={errors.contact_name}>
          <input className={inputCls} value={value.contact_name} onChange={set("contact_name")} maxLength={100} />
        </Field>
        <Field label={t("signup.phone")} error={errors.phone} optional>
          <input className={inputCls} type="tel" dir="ltr" value={value.phone} onChange={set("phone")} maxLength={30} />
        </Field>
      </Card>

      <Card className="space-y-4">
        <p className="font-semibold">{t("signup.location")}</p>
        <BigButton variant="secondary" onClick={locate} disabled={geo === "busy"}>
          {geo === "busy" ? <Loader2 aria-hidden className="h-6 w-6 animate-spin" /> : <LocateFixed aria-hidden className="h-6 w-6" />}
          {geo === "busy" ? t("signup.locating") : t("signup.use_location")}
        </BigButton>
        {geo === "fail" && <Note kind="warn">{t("signup.location_failed")}</Note>}
        {geo === "ok" ? <Note>{t("signup.location_ok")}</Note> : isDefault && <Note>{t("signup.location_default")}</Note>}
        <BigButton variant="secondary" onClick={() => setMapOpen(!mapOpen)} aria-expanded={mapOpen}>
          <MapPin aria-hidden className="h-6 w-6" />
          {mapOpen ? t("signup.map_close") : t("signup.map_open")}
        </BigButton>
        {mapOpen && (
          <>
            <p className="text-base text-stone-600">{t("signup.map_hint")}</p>
            <Suspense fallback={<Loading />}>
              <MapPicker
                lat={lat !== null && Math.abs(lat) <= 85 ? lat : Number(LIWA.lat)}
                lon={lon !== null && Math.abs(lon) <= 180 ? lon : Number(LIWA.lon)}
                label={t("signup.location")}
                onPick={(a, o) => onChange({ ...value, lat: a.toFixed(2), lon: o.toFixed(2) })}
              />
            </Suspense>
          </>
        )}
        <div className="grid grid-cols-2 gap-3">
          <Field label={t("signup.lat")} error={errors.lat}>
            <NumInput value={value.lat} onChange={set("lat")} />
          </Field>
          <Field label={t("signup.lon")} error={errors.lon}>
            <NumInput value={value.lon} onChange={set("lon")} />
          </Field>
        </div>
      </Card>
    </>
  );
}
