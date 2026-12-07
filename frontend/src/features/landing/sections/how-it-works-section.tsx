import { AccentHeading } from "../../../components/ui/accent-heading";
import { Panel } from "../../../components/ui/panel";
import { useMessages } from "../../../i18n/use-language";
import type { Messages } from "../../../i18n/messages/en";
import { sectionIds } from "../anchors";

type StepId = keyof Messages["howItWorks"]["steps"];

const STEP_ORDER: readonly StepId[] = ["upload", "analyse", "review", "decide"];

/** "01", "02", … */
function stepNumber(index: number): string {
  return String(index + 1).padStart(2, "0");
}

export function HowItWorksSection() {
  const { howItWorks } = useMessages();
  return (
    <Panel id={sectionIds.howItWorks} className="scroll-mt-4 px-6 py-10 sm:px-10">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <AccentHeading text={howItWorks.title} className="text-4xl text-ink-950 sm:text-5xl" />
        <p className="max-w-xs text-xs leading-relaxed text-ink-600">{howItWorks.note}</p>
      </div>
      <ol className="mt-10 grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
        {STEP_ORDER.map((id, index) => (
          <li key={id} className="border-t border-line pt-4">
            <span aria-hidden="true" className="font-display text-4xl text-brand-500">
              {stepNumber(index)}
            </span>
            <h3 className="mt-2 text-sm font-semibold text-ink-950">
              {howItWorks.steps[id].title}
            </h3>
            <p className="mt-1.5 text-xs leading-relaxed text-ink-600">
              {howItWorks.steps[id].text}
            </p>
          </li>
        ))}
      </ol>
    </Panel>
  );
}
