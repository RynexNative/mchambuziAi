import { Link, NavLink, Outlet } from "react-router";
import { LogoMark } from "../../components/brand/logo";
import { Disclaimer } from "../../components/disclaimer";
import { LanguageToggle } from "../../components/language-toggle";
import { useMessages } from "../../i18n/use-language";
import { brand } from "../../lib/brand";
import { cn } from "../../lib/cn";
import { routes } from "../../lib/routes";
import { useMe } from "../auth/use-auth";
import { AccountMenu } from "./account-menu";
import { navItems } from "./nav-items";

/** Header, navigation and footer around every signed-in page. */
export function AppShell() {
  const me = useMe();
  const messages = useMessages();
  const items = navItems(me.role, messages.app.nav);

  return (
    <div className="flex min-h-svh flex-col">
      <a
        href="#main"
        className="sr-only z-50 rounded-full bg-ink-950 px-4 py-2 text-white focus:not-sr-only focus:fixed focus:top-3 focus:left-3"
      >
        {messages.common.skipToContent}
      </a>
      <header className="sticky top-0 z-30 border-b border-line bg-canvas/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center gap-4 px-4 sm:px-6">
          <Link
            to={routes.app}
            className="flex items-center gap-2 text-[15px] font-bold whitespace-nowrap text-ink-950"
          >
            <LogoMark />
            <span className="hidden sm:inline">
              {brand.name} <span className="text-brand-500">{brand.suffix}</span>
            </span>
          </Link>
          <nav aria-label={messages.app.nav.label} className="min-w-0 flex-1 overflow-x-auto">
            <ul className="flex items-center gap-1">
              {items.map(({ to, label, icon: Icon }) => (
                <li key={to}>
                  <NavLink
                    to={to}
                    className={({ isActive }) =>
                      cn(
                        "flex items-center gap-2 rounded-full px-3 py-2 text-sm font-medium whitespace-nowrap transition-colors",
                        "focus-visible:outline-2 focus-visible:outline-brand-500",
                        isActive ? "bg-ink-950 text-white" : "text-ink-600 hover:bg-tint",
                      )
                    }
                  >
                    <Icon aria-hidden="true" className="size-4" />
                    <span className="hidden md:inline">{label}</span>
                    <span className="sr-only md:hidden">{label}</span>
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
          <LanguageToggle />
          <AccountMenu />
        </div>
      </header>
      <main id="main" className="mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6">
        <Outlet />
      </main>
      <footer className="border-t border-line px-4 py-4 text-center text-xs text-ink-400">
        <Disclaimer />
      </footer>
    </div>
  );
}
