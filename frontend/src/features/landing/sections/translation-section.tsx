import { AccentHeading } from "../../../components/ui/accent-heading";
import { Eyebrow } from "../../../components/ui/eyebrow";
import { Panel } from "../../../components/ui/panel";
import { useMessages } from "../../../i18n/use-language";
import { StatTile } from "../components/stat-tile";
import { landingImages } from "../images";

export function TranslationSection() {
  const { translation } = useMessages();
  return (
    <div className="grid gap-3 lg:grid-cols-[0.8fr_1fr]">
      <img
        src={landingImages.linkedPages}
        alt={translation.imageAlt}
        loading="lazy"
        className="aspect-[4/3] size-full rounded-[28px] rounded-tr-[45%] object-cover lg:aspect-auto"
      />
      <Panel className="flex flex-col justify-center px-6 py-10 sm:px-10">
        <Eyebrow className="text-brand-600">{translation.eyebrow}</Eyebrow>
        <AccentHeading
          text={translation.title}
          className="mt-4 text-4xl text-ink-950 sm:text-5xl"
        />
        <p className="mt-5 max-w-md text-sm leading-relaxed text-ink-600">{translation.body}</p>
        <div className="mt-6 grid gap-2 sm:grid-cols-2">
          <StatTile {...translation.stats.languages} />
          <StatTile {...translation.stats.types} />
        </div>
      </Panel>
    </div>
  );
}
