import { Droplets, FlaskConical, Languages, Palmtree, Sprout, TrendingDown, Truck } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link, NavLink, Outlet, useMatch } from "react-router-dom";

export default function Layout() {
  const { t, i18n } = useTranslation();
  const farm = useMatch("/f/:token/*");
  const token = farm?.params.token;

  return (
    <div className="mx-auto flex min-h-screen max-w-xl flex-col">
      <header className="flex items-center justify-between gap-2 bg-green-800 px-4 py-3 text-white">
        <Link to={token ? `/f/${token}` : "/"} className="flex items-center gap-2 text-lg font-bold">
          <Sprout aria-hidden className="h-7 w-7 text-green-200" />
          {t("app.title")}
        </Link>
        <button
          type="button"
          onClick={() => i18n.changeLanguage(i18n.language === "ar" ? "en" : "ar")}
          className="flex items-center gap-1 rounded-lg border border-green-300 px-3 py-2 text-base font-semibold"
        >
          <Languages aria-hidden className="h-5 w-5" />
          {t("nav.switch_language")}
        </button>
      </header>

      <main className="flex-1 px-4 py-5 pb-28">
        <Outlet />
        <footer className="mt-8 flex justify-center gap-6 text-base text-stone-600">
          <Link to="/privacy" className="underline">{t("nav.privacy")}</Link>
          {token && <Link to={`/f/${token}/data`} className="underline">{t("nav.my_data")}</Link>}
        </footer>
      </main>

      {token && (
        <nav className="fixed inset-x-0 bottom-0 mx-auto grid max-w-xl grid-cols-5 border-t border-stone-300 bg-white">
          <Tab to={`/f/${token}`} end icon={<Droplets className="h-7 w-7" />} label={t("nav.today")} />
          <Tab to={`/f/${token}/salinity`} icon={<FlaskConical className="h-7 w-7" />} label={t("nav.salinity")} />
          <Tab to={`/f/${token}/results`} icon={<TrendingDown className="h-7 w-7" />} label={t("nav.results")} />
          <Tab to={`/f/${token}/dates`} icon={<Palmtree className="h-7 w-7" />} label={t("nav.dates")} />
          <Tab to={`/f/${token}/pickup`} icon={<Truck className="h-7 w-7" />} label={t("nav.pickup")} />
        </nav>
      )}
    </div>
  );
}

function Tab({ to, icon, label, end }: { to: string; icon: React.ReactNode; label: string; end?: boolean }) {
  return (
    <NavLink
      to={to}
      end={end}
      className={({ isActive }) =>
        `flex flex-col items-center gap-1 py-3 text-sm font-semibold ${
          isActive ? "bg-green-50 text-green-800" : "text-stone-600"
        }`
      }
    >
      <span aria-hidden>{icon}</span>
      {label}
    </NavLink>
  );
}
