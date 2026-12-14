import { AlertTriangle, Download, Lock, Users } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { ApiError, api, type AdminFarmRow } from "../api";
import { BigButton, Card, Field, Note, errorText, inputCls } from "../components/ui";
import { fmt } from "../i18n";

const KEY = "adminPw";

export default function Team() {
  const { t } = useTranslation();
  const [pw, setPw] = useState(sessionStorage.getItem(KEY) ?? "");
  const [rows, setRows] = useState<AdminFarmRow[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [anonymize, setAnonymize] = useState(true);

  async function open(e?: React.FormEvent) {
    e?.preventDefault();
    setBusy(true);
    setError(null);
    try {
      setRows(await api.adminFarms(pw));
      sessionStorage.setItem(KEY, pw);
    } catch (err) {
      setRows(null);
      if (err instanceof ApiError && err.status === 401) setError(t("team.wrong_password"));
      else if (err instanceof ApiError && err.status === 503) setError(t("team.disabled"));
      else setError(errorText(err, t));
    } finally {
      setBusy(false);
    }
  }

  async function exportCsv() {
    try {
      const blob = await api.adminCsv(pw, anonymize);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `liwa-farms-${new Date().toISOString().slice(0, 10)}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(errorText(err, t));
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="flex items-center gap-2 text-2xl font-bold text-green-900">
        <Users aria-hidden className="h-8 w-8" />
        {t("team.title")}
      </h1>

      {rows === null && (
        <Card>
          <form onSubmit={open} className="space-y-3">
            <Field label={t("team.password")}>
              <input type="password" className={inputCls} value={pw} onChange={(e) => setPw(e.target.value)} />
            </Field>
            <BigButton type="submit" disabled={!pw || busy}>
              <Lock aria-hidden className="h-6 w-6" />
              {t("team.enter")}
            </BigButton>
          </form>
        </Card>
      )}

      {error && <Note kind="warn">{error}</Note>}

      {rows !== null && (
        <>
          <Card className="space-y-3">
            <label className="flex items-center gap-3 text-lg">
              <input
                type="checkbox"
                className="h-6 w-6 accent-green-700"
                checked={anonymize}
                onChange={(e) => setAnonymize(e.target.checked)}
              />
              {t("team.anonymize")}
            </label>
            <BigButton onClick={exportCsv}>
              <Download aria-hidden className="h-6 w-6" />
              {t("team.export")}
            </BigButton>
          </Card>

          {rows.length === 0 ? (
            <p className="text-stone-600">{t("team.no_farms")}</p>
          ) : (
            <div className="overflow-x-auto rounded-2xl border border-stone-200 bg-white">
              <table className="w-full text-base">
                <thead className="bg-stone-100 text-stone-700">
                  <tr>
                    {["farm", "palms", "days_active", "days_logged", "saved", "latest_ec"].map((k) => (
                      <th key={k} className="px-3 py-2 text-start font-semibold whitespace-nowrap">
                        {t(`team.${k}`)}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r) => (
                    <tr key={r.token} className="border-t border-stone-100">
                      <td className="px-3 py-2">
                        <Link to={`/f/${r.token}`} className="font-semibold text-green-800 underline">
                          {r.code}
                        </Link>
                        <span className="block text-sm text-stone-600">{r.farm_name}</span>
                      </td>
                      <td className="px-3 py-2">{fmt(r.palms)}</td>
                      <td className="px-3 py-2">{fmt(r.days_active)}</td>
                      <td className="px-3 py-2">{fmt(r.days_logged)}</td>
                      <td className="px-3 py-2 font-semibold">{fmt(r.litres_saved_total)}</td>
                      <td className="px-3 py-2 whitespace-nowrap">
                        {r.latest_ec_well === null ? "–" : fmt(r.latest_ec_well, 2)}
                        {r.ec_warning && (
                          <AlertTriangle aria-label={t("salinity.warning")} className="ms-1 inline h-5 w-5 text-amber-600" />
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </div>
  );
}
