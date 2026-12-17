import { ClipboardPen, Eye } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { Oasis } from "../components/Scene";
import { BigButton, Note } from "../components/ui";

export default function Home({ notFound = false }) {
  const { t } = useTranslation();
  const nav = useNavigate();
  return (
    <div className="space-y-5">
      {notFound && <Note kind="warn">{t("errors.page")}</Note>}
      <section className="overflow-hidden rounded-3xl border border-stone-200 bg-white shadow-sm lg:grid lg:grid-cols-2">
        <Oasis className="h-56 sm:h-72 lg:order-last lg:h-full" />
        <div className="space-y-5 p-6 sm:p-10 lg:py-16">
          <h1 className="text-3xl leading-tight font-semibold text-green-900 sm:text-5xl sm:leading-tight">{t("app.tagline")}</h1>
          <p className="text-lg leading-relaxed text-stone-700">{t("home.intro")}</p>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-1">
            <BigButton onClick={() => nav("/signup")}>
              <ClipboardPen aria-hidden className="h-6 w-6" />
              {t("home.signup")}
            </BigButton>
            <BigButton variant="secondary" onClick={() => nav("/f/demo-liwa")}>
              <Eye aria-hidden className="h-6 w-6" />
              {t("home.demo")}
            </BigButton>
          </div>
          <p className="text-stone-600">{t("home.have_link")}</p>
        </div>
      </section>
    </div>
  );
}
