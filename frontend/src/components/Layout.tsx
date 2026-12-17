import { Languages } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link, NavLink, Outlet, useMatch } from "react-router-dom";
import { DatesIcon, FrondIcon, PalmMark, SaltIcon, TankIcon, WaterIcon } from "./icons";

const TABS = [
  { key: "today", path: "", Icon: WaterIcon },
  { key: "salinity", path: "/salinity", Icon: SaltIcon },
  { key: "results", path: "/results", Icon: TankIcon },
  { key: "dates", path: "/dates", Icon: DatesIcon },
  { key: "pickup", path: "/pickup", Icon: FrondIcon },
];

export default function Layout() {
  const { t, i18n } = useTranslation();
  const farm = useMatch("/f/:token/*");
  const token = farm?.params.token;

  return (
    <div className="flex min-h-screen flex-col">
      <header className="bg-green-900 text-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-2.5 sm:px-6">
          <Link to={token ? `/f/${token}` : "/"} className="flex items-center gap-2 font-display text-lg leading-tight font-semibold sm:gap-3 sm:text-2xl">
            <PalmMark />
            {t("app.title")}
          </Link>
          {token && (
            <nav className="fixed inset-x-0 bottom-0 z-10 grid grid-cols-5 border-t border-stone-200 bg-white pb-[env(safe-area-inset-bottom)] text-stone-600 lg:static lg:flex lg:gap-1 lg:border-0 lg:bg-transparent lg:text-green-100">
              {TABS.map(({ key, path, Icon }) => (
                <NavLink
                  key={key}
                  to={`/f/${token}${path}`}
                  end={!path}
                  className={({ isActive }) =>
                    `flex flex-col items-center gap-1 border-t-3 py-2.5 text-sm font-medium lg:flex-row lg:gap-2 lg:rounded-full lg:border-0 lg:px-4 lg:py-2 lg:text-base ${
                      isActive
                        ? "border-amber-500 text-green-800 lg:bg-white/15 lg:text-white"
                        : "border-transparent lg:hover:bg-white/10"
                    }`
                  }
                >
                  <Icon className="h-7 w-7 lg:h-6 lg:w-6" />
                  {t(`nav.${key}`)}
                </NavLink>
              ))}
            </nav>
          )}
          <button
            type="button"
            onClick={() => i18n.changeLanguage(i18n.language === "ar" ? "en" : "ar")}
            className="flex min-h-11 shrink-0 items-center gap-1.5 rounded-full border border-white/35 px-4 text-base font-medium hover:bg-white/10"
          >
            <Languages aria-hidden className="h-5 w-5" />
            {t("nav.switch_language")}
          </button>
        </div>
      </header>

      <main className={`mx-auto w-full max-w-6xl flex-1 px-4 py-5 sm:px-6 sm:py-8 ${token ? "pb-28 lg:pb-8" : ""}`}>
        <Outlet />
        <footer className="mt-10 flex justify-center gap-6 text-base text-stone-600">
          <Link to="/privacy" className="underline underline-offset-4">{t("nav.privacy")}</Link>
          {token && <Link to={`/f/${token}/data`} className="underline underline-offset-4">{t("nav.my_data")}</Link>}
        </footer>
      </main>
    </div>
  );
}
