import { useMessages } from "../../../i18n/use-language";
import { cn } from "../../../lib/cn";

/** Sample pair shown on the landing page (illustrative, not a real analysis). */
const SAMPLE = {
  similarityPercent: 87,
  suspect: {
    lang: "sw",
    text: "Mabadiliko ya tabianchi yamepunguza mavuno ya mahindi kwa wakulima wadogo…",
  },
  source: {
    lang: "en",
    text: "Climate change has reduced maize yields among smallholder farmers…",
  },
} as const;

function Passage({ lang, text, tone }: { lang: string; text: string; tone: "sw" | "plain" }) {
  return (
    <p
      lang={lang}
      className={cn(
        "rounded-xl px-3 py-2.5 text-[12px] leading-snug text-ink-800",
        tone === "sw" ? "bg-match-sw" : "bg-surface ring-1 ring-line",
      )}
    >
      {text}
    </p>
  );
}

export function MatchPreviewCard({ className }: { className?: string }) {
  const { matchPreview } = useMessages();
  return (
    <figure
      aria-label={matchPreview.label}
      className={cn(
        "w-full max-w-[290px] rounded-2xl bg-surface/90 p-3.5 shadow-xl shadow-ink-950/10 ring-1 ring-white backdrop-blur",
        className,
      )}
    >
      <figcaption className="mb-2.5 flex items-center justify-between text-[11px] font-semibold">
        <span className="text-match-sw-ink">
          {matchPreview.type} · {matchPreview.languages}
        </span>
        <span className="text-ink-950" title={matchPreview.similarityLabel}>
          {SAMPLE.similarityPercent}%
        </span>
      </figcaption>
      <div className="flex flex-col gap-2">
        <Passage {...SAMPLE.suspect} tone="sw" />
        <Passage {...SAMPLE.source} tone="plain" />
      </div>
      <p className="mt-2.5 text-[11px] text-ink-400">{matchPreview.note}</p>
    </figure>
  );
}
