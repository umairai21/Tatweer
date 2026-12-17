import { MapPin } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { api, type AdminPickup } from "../api";
import { fmtDate, uaeDate } from "../i18n";
import { FrondIcon } from "./icons";
import { BigButton, Card, ErrorBox, Note, errorText, inputCls, useLoad } from "./ui";

export default function TeamPickups({ pw }: { pw: string }) {
  const { t } = useTranslation();
  const { data, error, reload } = useLoad(() => api.adminPickups(pw), [pw]);
  return (
    <section className="space-y-3">
      <h2 className="flex items-center gap-2 text-2xl font-semibold text-green-900">
        <FrondIcon className="h-8 w-8" />
        {t("team.pickups")}
      </h2>
      {error ? <ErrorBox error={error} onRetry={reload} /> : null}
      {data?.length === 0 && <p className="text-stone-600">{t("team.no_pickups")}</p>}
      <div className="grid gap-4 sm:grid-cols-2 sm:items-start lg:grid-cols-3">
        {data?.map((p) => <Row key={p.id} p={p} pw={pw} onChange={reload} />)}
      </div>
    </section>
  );
}

function Row({ p, pw, onChange }: { p: AdminPickup; pw: string; onChange: () => void }) {
  const { t } = useTranslation();
  const [date, setDate] = useState([p.scheduled_date ?? p.preferred_date, uaeDate()].sort()[1]); // never a past day
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const open = p.status === "requested" || p.status === "scheduled";

  async function update(status: "scheduled" | "collected" | "cancelled") {
    setBusy(true);
    setMsg(null);
    try {
      await api.updatePickup(pw, p.id, { status, scheduled_date: status === "scheduled" ? date : null });
      onChange();
    } catch (e) {
      setMsg(errorText(e, t));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="space-y-2">
      <p className="flex justify-between gap-2 text-lg font-bold">
        <span>{p.farm_name}</span>
        <span className={open ? "text-green-800" : "text-stone-500"}>{t(`pickup.status.${p.status}`)}</span>
      </p>
      <p>{fmtDate(p.scheduled_date ?? p.preferred_date)} · {t(`pickup.size.${p.load_size}`)}</p>
      {p.note && <p className="break-words text-stone-700">{p.note}</p>}
      {open && (
        <>
          <p>
            {p.contact_name} · <a dir="ltr" className="underline" href={`tel:${p.phone.replace(/[^+0-9]/g, "")}`}>{p.phone}</a>
          </p>
          <a
            className="inline-flex items-center gap-1 text-green-800 underline"
            href={`https://www.google.com/maps/search/?api=1&query=${p.lat},${p.lon}`}
            target="_blank"
            rel="noreferrer"
          >
            <MapPin aria-hidden className="h-5 w-5" />
            {t("team.open_map")}
          </a>
          <input type="date" aria-label={t("pickup.date")} className={inputCls} value={date} min={uaeDate()} max={uaeDate(60)} onChange={(e) => setDate(e.target.value)} />
          <BigButton disabled={busy || !date} onClick={() => update("scheduled")}>{t("team.schedule")}</BigButton>
          <div className="grid grid-cols-2 gap-2">
            <BigButton variant="secondary" disabled={busy} onClick={() => update("collected")}>{t("team.collected")}</BigButton>
            <BigButton variant="secondary" disabled={busy} onClick={() => window.confirm(t("pickup.cancel_confirm")) && update("cancelled")}>
              {t("common.cancel")}
            </BigButton>
          </div>
        </>
      )}
      {msg && <Note kind="warn">{msg}</Note>}
    </Card>
  );
}
