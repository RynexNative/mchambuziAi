import { ChevronDown, LogOut, UserRound } from "lucide-react";
import { useEffect, useId, useRef, useState } from "react";
import { Link } from "react-router";
import { useMessages } from "../../i18n/use-language";
import { routes } from "../../lib/routes";
import { useAuth, useMe } from "../auth/use-auth";

/** Who is signed in, a link to their account, and Log out. */
export function AccountMenu() {
  const me = useMe();
  const { logOut } = useAuth();
  const text = useMessages().app;
  const [open, setOpen] = useState(false);
  const menuId = useId();
  const rootRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const closeOnOutside = (event: MouseEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    };
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", closeOnOutside);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("mousedown", closeOnOutside);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, [open]);

  const name = me.full_name || me.email;
  return (
    <div ref={rootRef} className="relative">
      <button
        type="button"
        aria-expanded={open}
        aria-controls={menuId}
        aria-label={text.nav.openMenu}
        onClick={() => setOpen((v) => !v)}
        className="flex items-center gap-2 rounded-full py-1 pr-2 pl-1 text-sm text-ink-800 hover:bg-tint focus-visible:outline-2 focus-visible:outline-brand-500"
      >
        <span className="flex size-8 items-center justify-center rounded-full bg-ink-950 text-xs font-semibold text-white uppercase">
          {name.slice(0, 1)}
        </span>
        <span className="hidden max-w-40 truncate font-medium md:inline">{name}</span>
        <ChevronDown aria-hidden="true" className="size-4 text-ink-400" />
      </button>
      {open && (
        <div
          id={menuId}
          className="absolute right-0 z-40 mt-2 w-64 rounded-2xl bg-surface p-2 shadow-xl ring-1 ring-line"
        >
          <div className="px-3 py-2">
            <p className="truncate text-sm font-semibold text-ink-950">{name}</p>
            <p className="truncate text-xs text-ink-400">{me.email}</p>
            <p className="mt-1 text-xs text-ink-600">
              {text.roles[me.role]}
              {me.institution_name ? ` · ${me.institution_name}` : ""}
            </p>
          </div>
          <div className="my-1 border-t border-line" />
          <Link
            to={routes.account}
            onClick={() => setOpen(false)}
            className="flex items-center gap-2 rounded-xl px-3 py-2 text-sm text-ink-800 hover:bg-tint"
          >
            <UserRound aria-hidden="true" className="size-4" />
            {text.nav.account}
          </Link>
          <button
            type="button"
            onClick={logOut}
            className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-left text-sm text-ink-800 hover:bg-tint"
          >
            <LogOut aria-hidden="true" className="size-4" />
            {text.nav.logOut}
          </button>
        </div>
      )}
    </div>
  );
}
