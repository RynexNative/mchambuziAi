import { useMessages } from "../../i18n/use-language";
import { anchor, sectionIds } from "./anchors";
import { SiteFooter } from "./layout/site-footer";
import { CoverageSection } from "./sections/coverage-section";
import { DemoSection } from "./sections/demo-section";
import { FeatureStrip } from "./sections/feature-strip";
import { HeroSection } from "./sections/hero-section";
import { HowItWorksSection } from "./sections/how-it-works-section";
import { PrinciplesSection } from "./sections/principles-section";
import { RepositorySection } from "./sections/repository-section";
import { TranslationSection } from "./sections/translation-section";

function SkipLink() {
  const { common } = useMessages();
  return (
    <a
      href={anchor(sectionIds.main)}
      className="sr-only rounded-full bg-ink-950 px-4 py-2 text-sm text-white focus:not-sr-only focus:fixed focus:top-4 focus:left-4 focus:z-50"
    >
      {common.skipToContent}
    </a>
  );
}

/** Public landing page: section order follows the approved mockup. */
export function LandingPage() {
  return (
    <div className="mx-auto w-full max-w-[1200px] px-3 py-3 sm:px-5 sm:py-5">
      <SkipLink />
      <main className="flex flex-col gap-3">
        <HeroSection />
        <FeatureStrip />
        <TranslationSection />
        <RepositorySection />
        <HowItWorksSection />
        <PrinciplesSection />
        <CoverageSection />
        <DemoSection />
      </main>
      <SiteFooter />
    </div>
  );
}
