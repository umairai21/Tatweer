import { Camera, Loader2, Sprout } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { useParams } from "react-router-dom";
import { ApiError, api, type Ripeness } from "../api";
import { BigButton, Card, ErrorBox, Loading, Note, errorText, useLoad } from "../components/ui";

const STAGES = [
  { id: "kimri", colors: ["#5f8f35"] },
  { id: "khalal", colors: ["#e3b02f", "#b8322a"] },
  { id: "rutab", colors: ["#d9a441", "#8a4f22"] },
  { id: "tamr", colors: ["#4a2614"] },
];
const MAX_SIDE = 1280;

/** Shrink to a JPEG: faster on mobile data, and drops hidden data such as GPS. */
async function shrink(file: File): Promise<Blob> {
  const bmp = await createImageBitmap(file);
  const k = Math.min(1, MAX_SIDE / Math.max(bmp.width, bmp.height));
  const c = document.createElement("canvas");
  c.width = Math.max(1, Math.round(bmp.width * k));
  c.height = Math.max(1, Math.round(bmp.height * k));
  c.getContext("2d")!.drawImage(bmp, 0, 0, c.width, c.height);
  bmp.close();
  return new Promise((ok, fail) => c.toBlob((b) => (b ? ok(b) : fail(new Error("encode"))), "image/jpeg", 0.85));
}

export default function Dates() {
  const { token = "" } = useParams();
  const { t } = useTranslation();
  const { data, error, loading, reload } = useLoad(() => api.ripenessStatus(), []);
  const input = useRef<HTMLInputElement>(null);
  const answer = useRef<HTMLDivElement>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Ripeness | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  // The result sits below the photo: bring it into view on small screens.
  useEffect(() => {
    if (result || msg) answer.current?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [result, msg]);

  async function check(file: File) {
    setBusy(true);
    setMsg(null);
    setResult(null);
    setPreview(null);
    try {
      let photo: Blob;
      try {
        photo = await shrink(file);
      } catch {
        setMsg(t("dates.bad_photo"));
        return;
      }
      setPreview(URL.createObjectURL(photo));
      setResult(await api.checkRipeness(token, photo));
    } catch (e) {
      if (e instanceof ApiError && e.status === 429) setMsg(t("dates.limit"));
      else if (e instanceof ApiError && e.status === 502) setMsg(t("dates.failed"));
      else setMsg(errorText(e, t));
    } finally {
      setBusy(false);
    }
  }

  if (loading && !data) return <Loading />;
  if (error || !data) return <ErrorBox error={error} onRetry={reload} />;

  const isStage = result && STAGES.some((s) => s.id === result.stage);

  return (
    <div className="space-y-4">
      <h1 className="flex items-center gap-2 text-2xl font-bold text-green-900">
        <Sprout aria-hidden className="h-8 w-8" />
        {t("dates.title")}
      </h1>

      {data.photo_enabled ? (
        <Card className="space-y-3">
          <p className="text-lg">{t("dates.intro")}</p>
          <input
            ref={input}
            type="file"
            accept="image/*"
            className="hidden"
            aria-label={t("dates.take_photo")}
            onChange={(e) => {
              const file = e.target.files?.[0];
              e.target.value = "";
              if (file) check(file);
            }}
          />
          <BigButton onClick={() => input.current?.click()} disabled={busy}>
            {busy ? <Loader2 aria-hidden className="h-6 w-6 animate-spin" /> : <Camera aria-hidden className="h-6 w-6" />}
            {busy ? t("dates.checking") : t("dates.take_photo")}
          </BigButton>
          <p className="text-sm text-stone-600">{t("dates.privacy")}</p>
          {preview && <img src={preview} alt="" className="max-h-72 w-full rounded-xl object-contain" />}
        </Card>
      ) : (
        <Note>{t("dates.photo_off")}</Note>
      )}

      <div ref={answer} aria-live="polite" className="space-y-3">
        {msg && <Note kind="warn">{msg}</Note>}
        {result && !isStage && <Note kind="warn">{t(`dates.${result.stage}`)}</Note>}
        {result && isStage && (
          <>
            <StageCard id={result.stage} highlight />
            {result.confidence === "low" && <Note kind="warn">{t("dates.low_confidence")}</Note>}
            {result.mixed && <Note>{t("dates.mixed")}</Note>}
          </>
        )}
      </div>

      <h2 className="pt-2 text-xl font-bold">{t("dates.guide")}</h2>
      {STAGES.map((s) => <StageCard key={s.id} id={s.id} />)}
      <Note>{t("dates.disclaimer")}</Note>
    </div>
  );
}

function StageCard({ id, highlight }: { id: string; highlight?: boolean }) {
  const { t } = useTranslation();
  const colors = STAGES.find((s) => s.id === id)!.colors;
  return (
    <Card className={`flex items-center gap-4 ${highlight ? "border-2 border-green-700 bg-green-50" : ""}`}>
      <span aria-hidden className="flex shrink-0 gap-1">
        {colors.map((c) => <span key={c} className="h-12 w-7 rounded-full" style={{ background: c }} />)}
      </span>
      <div>
        <p className="text-xl font-bold">{t(`dates.stages.${id}.name`)}</p>
        <p className="text-lg">{t(`dates.stages.${id}.advice`)}</p>
      </div>
    </Card>
  );
}
