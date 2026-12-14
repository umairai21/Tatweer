import { ClipboardPen, Eye } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { BigButton, Card } from "../components/ui";

export default function Home() {
  const { t } = useTranslation();
  const nav = useNavigate();
  return (
    <div className="space-y-5">
      <Card>
        <h1 className="mb-3 text-2xl font-bold text-green-900">{t("app.tagline")}</h1>
        <p className="text-lg leading-relaxed">{t("home.intro")}</p>
      </Card>
      <BigButton onClick={() => nav("/signup")}>
        <ClipboardPen aria-hidden className="h-6 w-6" />
        {t("home.signup")}
      </BigButton>
      <BigButton variant="secondary" onClick={() => nav("/f/demo-liwa")}>
        <Eye aria-hidden className="h-6 w-6" />
        {t("home.demo")}
      </BigButton>
      <p className="text-center text-stone-600">{t("home.have_link")}</p>
    </div>
  );
}
