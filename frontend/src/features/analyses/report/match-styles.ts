import type { MatchType, Verdict } from "../../../types/contracts";
import type { BadgeTone } from "../../../components/ui/badge";

/**
 * Highlight per match type. Types differ by underline style as well as colour, so they can be
 * told apart in greyscale and by people who do not see colour well.
 */
export const HIGHLIGHT: Record<MatchType, string> = {
  exact: "bg-hl-exact decoration-hl-exact-line decoration-solid",
  translation: "bg-hl-translation decoration-hl-translation-line decoration-dotted",
  paraphrase: "bg-hl-paraphrase decoration-hl-paraphrase-line decoration-dashed",
};

/** Small swatch used in legends and type labels. */
export const SWATCH: Record<MatchType, string> = {
  exact: "bg-hl-exact ring-hl-exact-line",
  translation: "bg-hl-translation ring-hl-translation-line",
  paraphrase: "bg-hl-paraphrase ring-hl-paraphrase-line",
};

export const VERDICT_TONE: Record<Verdict, BadgeTone> = {
  plagiarism: "warning",
  unverified: "neutral",
  common_academic_phrase: "muted",
  properly_cited: "muted",
  false_match: "muted",
};

/** Bar and share colour per match type: the same colour as its swatch. */
export const TYPE_FILL: Record<MatchType, string> = {
  exact: "bg-hl-exact-line",
  translation: "bg-hl-translation-line",
  paraphrase: "bg-hl-paraphrase-line",
};
export const TYPE_TEXT: Record<MatchType, string> = {
  exact: "text-hl-exact-line",
  translation: "text-hl-translation-line",
  paraphrase: "text-hl-paraphrase-line",
};

/** Similarity scores are always printed in red. */
export const SCORE_TONE = "text-danger-600";
