import { AlertTriangle, Download, Lock, LogOut, Users } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { ApiError, api, type AdminFarmRow } from "../api";
import { BigButton, Card, Field, Note, Tick, errorText, inputCls, saveFile } from "../components/ui";
import TeamPickups from "../components/TeamPickups";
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
      saveFile(await api.adminCsv(pw, anonymize), `liwa-farms-${new Date().toLocaleDateString("en-CA")}.csv`);
    } catch (err) {
      setError(errorText(err, t));
    }
  }

  function signOut() {
    sessionStorage.removeItem(KEY);
    setPw("");
    setRows(null);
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
            <Tick checked={anonymize} onChange={setAnonymize}>{t("team.anonymize")}</Tick>
            <BigButton onClick={exportCsv}>
              <Download aria-hidden className="h-6 w-6" />
              {t("team.export")}
            </BigButton>
            <BigButton variant="secondary" onClick={signOut}>
              <LogOut aria-hidden className="h-6 w-6" />
              {t("team.sign_out")}
            </BigButton>
          </Card>

          <TeamPickups pw={pw} />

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
                        <Link to={`/f/${r.token}`} className="font-semibold whitespace-nowrap text-green-800 underline">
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
