import { ShieldCheck } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Card, PageTitle } from "../components/ui";

const SECTIONS = ["who", "what", "why", "where", "how_long", "rights", "advice"];
const CONTACT = import.meta.env.VITE_PRIVACY_CONTACT as string | undefined;

export default function Privacy() {
  const { t } = useTranslation();
  return (
    <div className="space-y-4">
      <PageTitle icon={<ShieldCheck aria-hidden className="h-8 w-8" />}>{t("privacy.title")}</PageTitle>
      <div className="grid gap-4 lg:grid-cols-2">
        {SECTIONS.map((k) => (
          <Card key={k}>
            <h2 className="mb-1 text-xl font-semibold text-green-900">{t(`privacy.${k}_title`)}</h2>
            <p className="text-lg leading-relaxed">{t(`privacy.${k}`)}</p>
          </Card>
        ))}
        <Card>
          <h2 className="mb-1 text-xl font-semibold text-green-900">{t("privacy.contact_title")}</h2>
          {CONTACT ? (
            <a href={`mailto:${CONTACT}`} className="text-lg underline" dir="ltr">
              {CONTACT}
            </a>
          ) : (
            <p className="text-lg leading-relaxed">{t("privacy.contact")}</p>
          )}
        </Card>
      </div>
    </div>
  );
}
