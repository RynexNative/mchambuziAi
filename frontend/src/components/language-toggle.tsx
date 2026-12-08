import { useLanguage } from "../i18n/use-language";
import { UI_LANGUAGES } from "../i18n/languages";
import { cn } from "../lib/cn";

/** EN | SW segmented switch (landing page and login). */
export function LanguageToggle() {
  const { language, setLanguage, messages } = useLanguage();
  return (
    <div
      role="group"
      aria-label={messages.common.languageSwitch}
      className="inline-flex rounded-full bg-surface/80 p-1 shadow-sm ring-1 ring-line"
    >
      {UI_LANGUAGES.map((option) => (
        <button
          key={option}
          type="button"
          lang={option}
          aria-pressed={option === language}
          onClick={() => setLanguage(option)}
          className={cn(
            "h-7 min-w-9 rounded-full px-2.5 text-xs font-semibold uppercase transition-colors",
            "focus-visible:outline-2 focus-visible:outline-brand-500",
            option === language
              ? "bg-ink-950 text-white"
              : "text-ink-600 hover:bg-tint hover:text-brand-600",
          )}
        >
          {option}
        </button>
      ))}
    </div>
  );
}
