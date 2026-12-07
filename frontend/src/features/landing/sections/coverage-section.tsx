import { Panel } from "../../../components/ui/panel";
import { useMessages } from "../../../i18n/use-language";
import { sectionIds } from "../anchors";

function CoverageColumn({ title, text }: { title: string; text: string }) {
  return (
    <div>
      <h2 className="font-display text-3xl text-ink-950">{title}</h2>
      <p className="mt-3 text-xs leading-relaxed text-ink-600">{text}</p>
    </div>
  );
}

/** Honest coverage: what is compared and, just as visibly, what is not. */
export function CoverageSection() {
  const { coverage } = useMessages();
  return (
    <Panel
      id={sectionIds.coverage}
      className="grid scroll-mt-4 gap-8 px-6 py-10 sm:px-10 md:grid-cols-2 md:gap-16"
    >
      <CoverageColumn {...coverage.compared} />
      <CoverageColumn {...coverage.notYet} />
    </Panel>
  );
}
