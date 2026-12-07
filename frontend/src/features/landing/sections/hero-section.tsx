import { ArrowRight, Play } from "lucide-react";
import { AccentHeading } from "../../../components/ui/accent-heading";
import { ButtonLink } from "../../../components/ui/button-link";
import { Eyebrow } from "../../../components/ui/eyebrow";
import { useMessages } from "../../../i18n/use-language";
import { routes } from "../../../lib/routes";
import { anchor, sectionIds } from "../anchors";
import { MatchPreviewCard } from "../components/match-preview-card";
import { landingImages } from "../images";
import { SiteHeader } from "../layout/site-header";

function HeroBackground({ alt }: { alt: string }) {
  return (
    <>
      <img
        src={landingImages.heroReader}
        alt={alt}
        fetchPriority="high"
        className="absolute inset-0 size-full object-cover object-[70%_center]"
      />
      {/* Keeps the text side light enough to read on every screen size. */}
      <div className="absolute inset-0 bg-linear-to-b from-canvas/90 via-canvas/75 to-canvas/30 lg:bg-linear-to-r lg:from-canvas/95 lg:via-canvas/60 lg:to-transparent" />
    </>
  );
}

function HeroActions() {
  const { hero } = useMessages();
  return (
    <div className="flex flex-wrap items-center gap-3">
      <ButtonLink href={routes.login}>
        {hero.primaryCta} <ArrowRight className="size-4" aria-hidden="true" />
      </ButtonLink>
      <ButtonLink href={anchor(sectionIds.howItWorks)} variant="light" className="pl-2">
        <span className="inline-flex size-8 items-center justify-center rounded-full bg-ink-950 text-white">
          <Play className="size-3 fill-current" aria-hidden="true" />
        </span>
        {hero.secondaryCta}
      </ButtonLink>
    </div>
  );
}

export function HeroSection() {
  const { hero } = useMessages();
  return (
    <section className="relative isolate overflow-hidden rounded-[28px] bg-tint">
      <HeroBackground alt={hero.imageAlt} />
      <div className="relative">
        <SiteHeader />
        <div
          id={sectionIds.main}
          tabIndex={-1}
          className="grid gap-10 px-6 pt-10 pb-10 outline-none sm:px-10 lg:grid-cols-[1fr_auto] lg:items-end lg:pt-20 lg:pb-16"
        >
          <div className="max-w-xl">
            <Eyebrow className="text-brand-600">{hero.eyebrow}</Eyebrow>
            <AccentHeading
              as="h1"
              text={hero.title}
              className="mt-5 text-5xl text-ink-950 sm:text-6xl lg:max-w-[540px] lg:text-[76px]"
            />
            <p className="mt-6 max-w-md text-[15px] leading-relaxed text-ink-800">{hero.lead}</p>
            <div className="mt-8">
              <HeroActions />
            </div>
          </div>
          <MatchPreviewCard className="lg:mr-6 lg:mb-2" />
        </div>
      </div>
    </section>
  );
}
