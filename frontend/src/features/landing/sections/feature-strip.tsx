import { Copy, Languages, Sparkles, TextQuote, type LucideIcon } from "lucide-react";
import { Panel } from "../../../components/ui/panel";
import { useMessages } from "../../../i18n/use-language";
import type { Messages } from "../../../i18n/messages/en";
import { IconBadge } from "../components/icon-badge";

type FeatureId = keyof Messages["features"];

const FEATURES: ReadonlyArray<{ id: FeatureId; icon: LucideIcon }> = [
  { id: "exact", icon: Copy },
  { id: "paraphrase", icon: TextQuote },
  { id: "translation", icon: Languages },
  { id: "review", icon: Sparkles },
];

export function FeatureStrip() {
  const { features } = useMessages();
  return (
    <Panel className="px-6 py-6 sm:px-8">
      <ul className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
        {FEATURES.map(({ id, icon }) => (
          <li key={id} className="flex gap-3">
            <IconBadge icon={icon} />
            <div>
              <h3 className="text-sm font-semibold text-ink-950">{features[id].title}</h3>
              <p className="mt-1 text-xs leading-relaxed text-ink-600">{features[id].text}</p>
            </div>
          </li>
        ))}
      </ul>
    </Panel>
  );
}
