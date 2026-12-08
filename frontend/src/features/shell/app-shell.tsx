import { Menu, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, Outlet } from "react-router";
import { LogoMark } from "../../components/brand/logo";
import { Disclaimer } from "../../components/disclaimer";
import { useMessages } from "../../i18n/use-language";
import { brand } from "../../lib/brand";
import { routes } from "../../lib/routes";
import { useApplyTheme } from "../../lib/theme";
import { Sidebar } from "./sidebar";

/** Sidebar (a drawer on small screens), page and footer around every signed-in page. */
export function AppShell() {
  const messages = useMessages();
  const [drawerOpen, setDrawerOpen] = useState(false);
  useApplyTheme();

  useEffect(() => {
    if (!drawerOpen) return;
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setDrawerOpen(false);
    };
    document.addEventListener("keydown", closeOnEscape);
    return () => document.removeEventListener("keydown", closeOnEscape);
  }, [drawerOpen]);

  return (
    <div className="min-h-svh lg:flex">
      <a
        href="#main"
        className="sr-only z-50 rounded-full bg-spine px-4 py-2 text-white focus:not-sr-only focus:fixed focus:top-3 focus:left-3"
      >
        {messages.common.skipToContent}
      </a>

      <aside className="sticky top-0 hidden h-svh w-64 shrink-0 lg:block">
        <Sidebar docked />
      </aside>

      <header className="sticky top-0 z-30 flex h-14 items-center justify-between bg-spine px-4 lg:hidden">
        <Link to={routes.app} className="flex items-center gap-2 text-[15px] font-bold text-white">
          <LogoMark className="size-7" />
          <span>
            {brand.name} <span className="text-brand-300">{brand.suffix}</span>
          </span>
        </Link>
        <button
          type="button"
          aria-expanded={drawerOpen}
          aria-label={messages.app.nav.openMenu}
          onClick={() => setDrawerOpen(true)}
          className="rounded-lg p-2 text-white hover:bg-white/10 focus-visible:outline-2 focus-visible:outline-brand-300"
        >
          <Menu aria-hidden="true" className="size-5" />
        </button>
      </header>

      {drawerOpen && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button
            type="button"
            aria-label={messages.app.nav.closeMenu}
            onClick={() => setDrawerOpen(false)}
            className="absolute inset-0 bg-spine/60"
          />
          <div className="absolute inset-y-0 left-0 w-72 max-w-[85vw] shadow-2xl">
            <Sidebar docked={false} onNavigate={() => setDrawerOpen(false)} />
            <button
              type="button"
              aria-label={messages.app.nav.closeMenu}
              onClick={() => setDrawerOpen(false)}
              className="absolute top-5 right-4 rounded-lg p-1.5 text-white/70 hover:bg-white/10 hover:text-white focus-visible:outline-2 focus-visible:outline-brand-300"
            >
              <X aria-hidden="true" className="size-5" />
            </button>
          </div>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <main id="main" className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-8 lg:py-10">
          <Outlet />
        </main>
        <footer className="border-t border-line px-4 py-4 text-center text-xs text-ink-400">
          <Disclaimer />
        </footer>
      </div>
    </div>
  );
}
