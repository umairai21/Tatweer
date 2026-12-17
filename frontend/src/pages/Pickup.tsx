import { CalendarCheck, Loader2, Truck } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useParams } from "react-router-dom";
import { ApiError, api, type LoadSize } from "../api";
import { Oasis } from "../components/Scene";
import { FrondIcon } from "../components/icons";
import { BigButton, Card, Choice, ErrorBox, Field, Loading, Note, PageTitle, asciiDigits, errorText, inputCls, useLoad } from "../components/ui";
import { fmtDate, uaeDate } from "../i18n";

const OPEN = ["requested", "scheduled"];

export default function Pickup() {
  const { token = "" } = useParams();
  const { t } = useTranslation();
  const { data, error, loading, reload } = useLoad(() => api.pickups(token), [token]);
  const [date, setDate] = useState(uaeDate(1));
  const [size, setSize] = useState<LoadSize>("medium");
  const [phone, setPhone] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  async function run(action: () => Promise<unknown>) {
    setBusy(true);
    setMsg(null);
    try {
      await action();
      reload();
    } catch (e) {
      if (e instanceof ApiError && e.status === 409)
        reload(); // changed elsewhere: show the latest
      else if (e instanceof ApiError && e.status === 422) setMsg(t("pickup.check_form"));
      else setMsg(errorText(e, t));
    } finally {
      setBusy(false);
    }
  }

  if (loading && !data) return <Loading />;
  if (error || !data) return <ErrorBox error={error} onRetry={reload} />;

  const open = data.find((p) => OPEN.includes(p.status));
  const past = data.filter((p) => !OPEN.includes(p.status));
  const phoneOk = /^\+?[0-9][0-9 -]{5,18}[0-9]$/.test(asciiDigits(phone).trim());
  const valid = phoneOk && date >= uaeDate() && date <= uaeDate(60);

  return (
    <div className="space-y-4">
      <PageTitle icon={<FrondIcon className="h-8 w-8" />}>{t("pickup.title")}</PageTitle>
      {msg && <Note kind="warn">{msg}</Note>}

      <div className="grid gap-4 lg:grid-cols-2 lg:items-start lg:gap-6">
        {open ? (
          <Card className="space-y-3 border-green-300 bg-green-50">
            <p className="flex items-center gap-2 text-xl font-bold text-green-900">
              <CalendarCheck aria-hidden className="h-8 w-8 shrink-0" />
              {t(`pickup.status.${open.status}`)}
            </p>
            <p className="text-2xl font-bold">{fmtDate(open.scheduled_date ?? open.preferred_date)}</p>
            <p className="text-lg">{t(`pickup.size.${open.load_size}`)}</p>
            {open.note && <p className="text-lg break-words">{open.note}</p>}
            {open.status === "requested" && <p className="text-lg">{t("pickup.wait")}</p>}
            <BigButton
              variant="secondary"
              disabled={busy}
              onClick={() => window.confirm(t("pickup.cancel_confirm")) && run(() => api.cancelPickup(token, open.id))}
            >
              {t("pickup.cancel")}
            </BigButton>
          </Card>
        ) : (
          <Card className="space-y-4">
            <p className="text-lg">{t("pickup.intro")}</p>
            <Field label={t("pickup.date")}>
              <input type="date" className={inputCls} value={date} min={uaeDate()} max={uaeDate(60)} onChange={(e) => setDate(e.target.value)} />
            </Field>
            <div>
              <p className="mb-1 font-semibold">{t("pickup.how_much")}</p>
              <Choice
                value={size}
                onChange={setSize}
                options={(["small", "medium", "large"] as const).map((v, i) => ({
                  value: v,
                  label: t(`pickup.size_short.${v}`),
                  icon: (
                    <span className="flex">
                      {Array.from({ length: i + 1 }, (_, n) => (
                        <FrondIcon key={n} className="-mx-1 h-7 w-7" />
                      ))}
                    </span>
                  ),
                }))}
              />
              <p className="mt-1 text-sm text-stone-600">{t(`pickup.size.${size}`)}</p>
            </div>
            <Field label={t("signup.phone")} hint={t("pickup.phone_hint")}>
              <input
                type="tel"
                dir="ltr"
                autoComplete="tel"
                className={inputCls}
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                maxLength={21}
              />
            </Field>
            <Field label={t("pickup.note")} optional>
              <input className={inputCls} value={note} onChange={(e) => setNote(e.target.value)} maxLength={300} />
            </Field>
            <BigButton
              disabled={!valid || busy}
              onClick={() =>
                run(() =>
                  api.bookPickup(token, { preferred_date: date, load_size: size, phone: asciiDigits(phone).trim(), note: note.trim() || null }),
                )
              }
            >
              {busy ? <Loader2 aria-hidden className="h-6 w-6 animate-spin" /> : <Truck aria-hidden className="h-6 w-6" />}
              {busy ? t("common.saving") : t("pickup.book")}
            </BigButton>
          </Card>
        )}

        <div className="space-y-4">
          <Oasis className="hidden h-72 rounded-3xl lg:block" />
          {past.length > 0 && (
            <Card>
              <h2 className="mb-2 text-2xl font-semibold text-green-900">{t("pickup.past")}</h2>
              {past.map((p) => (
                <p key={p.id} className="flex justify-between border-t border-stone-100 py-2">
                  <span>{fmtDate(p.scheduled_date ?? p.preferred_date)}</span>
                  <span className="font-semibold">{t(`pickup.status.${p.status}`)}</span>
                </p>
              ))}
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
