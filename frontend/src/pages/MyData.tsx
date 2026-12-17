import { Check, Download, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import FarmDetails, { detailErrors, emptyDetails, toContact } from "../components/FarmDetails";
import { BigButton, Card, ErrorBox, Loading, Note, PageTitle, errorText, saveFile, useLoad } from "../components/ui";

/** See, correct, download or delete everything stored about a farm. */
export default function MyData() {
  const { token = "" } = useParams();
  const { t } = useTranslation();
  const nav = useNavigate();
  const { data, error, loading, reload } = useLoad(() => api.farm(token), [token]);
  const [details, setDetails] = useState(emptyDetails);
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);

  useEffect(() => {
    if (data) setDetails({ ...data, phone: data.phone ?? "", lat: String(data.lat), lon: String(data.lon) });
  }, [data]);

  if (loading && !data) return <Loading />;
  if (error || !data) return <ErrorBox error={error} onRetry={reload} />;

  const errors = detailErrors(details);

  async function run(action: () => Promise<unknown>, done?: string) {
    setBusy(true);
    setMsg(null);
    try {
      await action();
      if (done) setMsg({ ok: true, text: t(done) });
    } catch (e) {
      setMsg({ ok: false, text: errorText(e, t) });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-5">
      <PageTitle>{t("mydata.title")}</PageTitle>
      {msg && <Note kind={msg.ok ? "info" : "warn"}>{msg.text}</Note>}

      <div className="grid gap-5 lg:grid-cols-2 lg:items-start">
        <div className="space-y-5">
          <FarmDetails value={details} onChange={setDetails} errors={errors} />
          <BigButton
            disabled={busy || Object.keys(errors).length > 0}
            onClick={() => run(() => api.correctFarm(token, toContact(details)), "mydata.corrected")}
          >
            <Check aria-hidden className="h-6 w-6" />
            {t("mydata.correct")}
          </BigButton>
        </div>

        <div className="space-y-5">
          <Card className="space-y-3">
            <p className="text-lg">{t("mydata.download_hint")}</p>
            <BigButton
              variant="secondary"
              disabled={busy}
              onClick={() =>
                run(async () => {
                  const copy = JSON.stringify(await api.exportFarm(token), null, 2);
                  saveFile(new Blob([copy], { type: "application/json" }), "my-farm-data.json");
                })
              }
            >
              <Download aria-hidden className="h-6 w-6" />
              {t("mydata.download")}
            </BigButton>
          </Card>

          <Card className="space-y-3">
            <p className="text-lg">{t(confirming ? "mydata.delete_confirm" : "mydata.delete_hint")}</p>
            <BigButton
              variant="danger"
              disabled={busy}
              onClick={() =>
                confirming
                  ? run(async () => {
                      await api.deleteFarm(token);
                      nav("/", { replace: true });
                    })
                  : setConfirming(true)
              }
            >
              <Trash2 aria-hidden className="h-6 w-6" />
              {t(confirming ? "mydata.delete_yes" : "mydata.delete")}
            </BigButton>
            {confirming && (
              <BigButton variant="secondary" onClick={() => setConfirming(false)} disabled={busy}>
                {t("common.cancel")}
              </BigButton>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}
