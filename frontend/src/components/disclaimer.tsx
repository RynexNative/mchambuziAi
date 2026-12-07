import { useMessages } from "../i18n/use-language";

/** Core principle 1: the tool assists; a human reviewer decides. */
export function Disclaimer({ className }: { className?: string }) {
  return <span className={className}>{useMessages().common.disclaimer}</span>;
}
