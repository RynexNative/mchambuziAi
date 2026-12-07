import { LogoMark } from "../../../components/brand/logo";
import { Disclaimer } from "../../../components/disclaimer";
import { useMessages } from "../../../i18n/use-language";
import { brandFullName } from "../../../lib/brand";
import { anchor, sectionIds } from "../anchors";

const COPYRIGHT_YEAR = new Date().getFullYear();

export function SiteFooter() {
  const { footer } = useMessages();
  const links = [
    { href: anchor(sectionIds.coverage), label: footer.links.coverage },
    { href: anchor(sectionIds.principles), label: footer.links.privacy },
    { href: anchor(sectionIds.demo), label: footer.links.contact },
  ];
  return (
    <footer className="flex flex-col gap-4 px-6 py-6 text-xs text-ink-600 sm:flex-row sm:items-center sm:justify-between sm:px-4">
      <p className="flex items-center gap-2">
        <LogoMark className="size-5 rounded-md [&>svg]:size-3" />
        <span>
          © {COPYRIGHT_YEAR} {brandFullName} · <Disclaimer />
        </span>
      </p>
      <ul className="flex gap-6">
        {links.map((link) => (
          <li key={link.href}>
            <a href={link.href} className="hover:text-brand-600">
              {link.label}
            </a>
          </li>
        ))}
      </ul>
    </footer>
  );
}
