import { Check } from "lucide-react";
import { AccentHeading } from "../../../components/ui/accent-heading";
import { Eyebrow } from "../../../components/ui/eyebrow";
import { useMessages } from "../../../i18n/use-language";
import type { Messages } from "../../../i18n/messages/en";
import { sectionIds } from "../anchors";
import { landingImages } from "../images";

type PrincipleId = keyof Messages["principles"]["items"];

const PRINCIPLE_ORDER: readonly PrincipleId[] = ["verdict", "citation", "coverage", "privacy"];

function PrincipleList() {
  const { items } = useMessages().principles;
  return (
    <ul className="mt-8 flex flex-col gap-5">
      {PRINCIPLE_ORDER.map((id) => (
        <li key={id} className="flex gap-3">
          <Check className="mt-0.5 size-4 shrink-0 text-brand-300" aria-hidden="true" />
          <div>
            <h3 className="text-sm font-semibold text-white">{items[id].title}</h3>
            <p className="mt-0.5 text-xs leading-relaxed text-white/65">{items[id].text}</p>
          </div>
        </li>
      ))}
    </ul>
  );
}

export function PrinciplesSection() {
  const { principles } = useMessages();
  return (
    <div id={sectionIds.principles} className="grid scroll-mt-4 gap-3 lg:grid-cols-[1.5fr_1fr]">
      <section className="flex flex-col justify-center rounded-[28px] bg-ink-950 px-6 py-12 sm:px-10">
        <Eyebrow className="text-brand-300">{principles.eyebrow}</Eyebrow>
        <AccentHeading
          text={principles.title}
          className="mt-4 text-4xl text-white sm:text-5xl"
          accentClassName="text-brand-300"
        />
        <PrincipleList />
      </section>
      <img
        src={landingImages.reviewer}
        alt={principles.imageAlt}
        loading="lazy"
        className="aspect-[4/5] size-full rounded-[28px] rounded-b-[50%] object-cover lg:aspect-auto"
      />
    </div>
  );
}
