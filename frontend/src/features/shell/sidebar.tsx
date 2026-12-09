import { LogOut, UserRound } from "lucide-react";
import { Link, NavLink } from "react-router";
import { LogoMark } from "../../components/brand/logo";
import { useMessages } from "../../i18n/use-language";
import { brand } from "../../lib/brand";
import { cn } from "../../lib/cn";
import { routes } from "../../lib/routes";
import { useAuth, useMe } from "../auth/use-auth";
import { navGroups } from "./nav-items";

/**
 * The ink "spine" of the app. Docked on wide screens, where the current page is a tab in the
 * page colour that joins the page itself (see `.nav-tab` in index.css); inside the mobile
 * drawer the current page is a plain highlight.
 */
export function Sidebar({ docked, onNavigate }: { docked: boolean; onNavigate?: () => void }) {
  const me = useMe();
  const { logOut } = useAuth();
  const text = useMessages().app;
  const groups = navGroups(me.role, text.nav);
  const name = me.full_name || me.email;

  return (
    <div className="flex h-full flex-col bg-spine text-white/70">
      <div className="px-6 pt-6 pb-8">
        <Link
          to={routes.app}
          onClick={onNavigate}
          className="group flex items-center gap-2.5 rounded-lg text-[15px] font-bold tracking-tight text-white focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-brand-300"
        >
          <LogoMark className="transition-transform duration-300 group-hover:-rotate-6 motion-reduce:transition-none" />
          <span>
            {brand.name} <span className="text-brand-300">{brand.suffix}</span>
          </span>
        </Link>
        {me.institution_name && (
          <p className="mt-6 font-display text-2xl leading-tight text-balance text-white">
            {me.institution_name}
          </p>
        )}
        <p className={cn("text-sm text-white/50", me.institution_name ? "mt-1" : "mt-6")}>
          {text.roles[me.role]}
        </p>
      </div>

      <nav aria-label={text.nav.label} className="flex-1 overflow-y-auto pb-6">
        {groups.map((group) => (
          <div key={group.label} className="mb-6">
            {groups.length > 1 && (
              <p className="mb-2 px-6 text-xs font-medium text-white/40">{group.label}</p>
            )}
            <ul className={cn("flex flex-col gap-1", docked ? "pl-3" : "px-3")}>
              {group.items.map(({ to, label, icon: Icon }) => (
                <li key={to}>
                  <NavLink
                    to={to}
                    onClick={onNavigate}
                    className={({ isActive }) =>
                      cn(
                        "group flex items-center gap-3 py-2 pr-3 pl-2 text-sm font-medium",
                        "transition-[background-color,color] duration-200 motion-reduce:transition-none",
                        "focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-brand-300",
                        docked ? "nav-tab rounded-l-2xl" : "rounded-xl",
                        isActive
                          ? docked
                            ? "bg-canvas font-semibold text-ink-950"
                            : "bg-white/10 font-semibold text-white"
                          : "hover:bg-white/[0.07] hover:text-white",
                      )
                    }
                  >
                    {({ isActive }) => (
                      <>
                        {/* The icon sits in a small chip: violet on the current page, lit on hover. */}
                        <span
                          className={cn(
                            "flex size-8 shrink-0 items-center justify-center rounded-lg",
                            "transition-[background-color,color,transform] duration-200 motion-reduce:transition-none",
                            isActive
                              ? "bg-linear-to-br from-brand-500 to-sky-500 text-white shadow-md shadow-brand-600/30"
                              : "bg-white/[0.06] text-white/70 group-hover:scale-105 group-hover:bg-white/10 group-hover:text-brand-300",
                          )}
                        >
                          <Icon aria-hidden="true" className="size-4" />
                        </span>
                        <span className="truncate">{label}</span>
                      </>
                    )}
                  </NavLink>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </nav>

      <div className="border-t border-white/10 px-6 py-5">
        <div className="flex items-center gap-3">
          <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-white/10 text-sm font-semibold text-white uppercase">
            {name.slice(0, 1)}
          </span>
          <div className="min-w-0">
            <p className="truncate text-sm font-medium text-white">{name}</p>
            {me.full_name && <p className="truncate text-xs text-white/50">{me.email}</p>}
          </div>
        </div>
        <div className="mt-4 flex flex-wrap gap-x-4 gap-y-2 text-sm">
          <Link
            to={routes.account}
            onClick={onNavigate}
            className="flex items-center gap-1.5 rounded transition-colors hover:text-brand-300 focus-visible:outline-2 focus-visible:outline-brand-300"
          >
            <UserRound aria-hidden="true" className="size-4" />
            {text.nav.account}
          </Link>
          <button
            type="button"
            onClick={logOut}
            className="flex items-center gap-1.5 rounded transition-colors hover:text-brand-300 focus-visible:outline-2 focus-visible:outline-brand-300"
          >
            <LogOut aria-hidden="true" className="size-4" />
            {text.nav.logOut}
          </button>
        </div>
      </div>
    </div>
  );
}
