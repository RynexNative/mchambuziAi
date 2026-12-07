import { Logo } from "../../../components/brand/logo";
import { LanguageToggle } from "../../../components/language-toggle";
import { ButtonLink } from "../../../components/ui/button-link";
import { useMessages } from "../../../i18n/use-language";
import { routes } from "../../../lib/routes";
import { anchor, sectionIds } from "../anchors";

function NavLinks() {
  const { nav } = useMessages();
  const links = [
    { href: anchor(sectionIds.howItWorks), label: nav.howItWorks },
    { href: anchor(sectionIds.coverage), label: nav.sources },
    { href: anchor(sectionIds.principles), label: nav.privacy },
    { href: anchor(sectionIds.demo), label: nav.institutions },
  ];
  return (
    <nav aria-label={nav.label} className="hidden lg:block">
      <ul className="flex items-center gap-7 text-[13px] font-medium text-ink-800">
        {links.map((link) => (
          <li key={link.href}>
            <a href={link.href} className="hover:text-brand-600">
              {link.label}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  );
}

export function SiteHeader() {
  const { common } = useMessages();
  return (
    <header className="relative z-10 flex items-center justify-between gap-3 px-5 py-5 sm:px-10 sm:py-6">
      <Logo />
      <NavLinks />
      <div className="flex items-center gap-2">
        <LanguageToggle />
        <ButtonLink href={routes.login} variant="dark" size="sm">
          {common.logIn}
        </ButtonLink>
      </div>
    </header>
  );
}
