import { Monitor, Moon, Sun, type LucideIcon } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/card";
import { UI_LANGUAGES, type UiLanguage } from "../../i18n/languages";
import { useLanguage } from "../../i18n/use-language";
import { cn } from "../../lib/cn";
import { setThemeChoice, useThemeChoice, type ThemeChoice } from "../../lib/theme";

const LANGUAGE_NAMES: Record<UiLanguage, string> = { en: "English", sw: "Kiswahili" };
const THEME_ICONS: Record<ThemeChoice, LucideIcon> = { system: Monitor, light: Sun, dark: Moon };

/** Interface language and light / dark appearance, remembered in this browser. */
export function PreferencesCard() {
  const { language, setLanguage, messages } = useLanguage();
  const text = messages.app.account;
  const theme = useThemeChoice();
  const themeLabels: Record<ThemeChoice, string> = {
    system: text.themeSystem,
    light: text.themeLight,
    dark: text.themeDark,
  };

  return (
    <Card>
      <CardHeader title={text.preferences} />
      <div className="flex flex-col gap-5 px-5 py-4">
        <Choices
          label={text.language}
          options={UI_LANGUAGES.map((option) => ({
            value: option,
            label: LANGUAGE_NAMES[option],
            lang: option,
          }))}
          value={language}
          onChange={setLanguage}
        />
        <Choices
          label={text.appearance}
          options={(["system", "light", "dark"] as const).map((option) => ({
            value: option,
            label: themeLabels[option],
            icon: THEME_ICONS[option],
          }))}
          value={theme}
          onChange={setThemeChoice}
        />
        <p className="text-xs text-ink-400">{text.preferencesHint}</p>
      </div>
    </Card>
  );
}

function Choices<T extends string>({
  label,
  options,
  value,
  onChange,
}: {
  label: string;
  options: { value: T; label: string; icon?: LucideIcon; lang?: string }[];
  value: T;
  onChange: (value: T) => void;
}) {
  return (
    <div role="group" aria-label={label}>
      <p className="mb-2 text-sm font-medium text-ink-800">{label}</p>
      <div className="flex flex-wrap gap-2">
        {options.map(({ value: option, label: name, icon: Icon, lang }) => (
          <button
            key={option}
            type="button"
            lang={lang}
            aria-pressed={option === value}
            onClick={() => onChange(option)}
            className={cn(
              "flex items-center gap-2 rounded-full px-4 py-2 text-sm font-medium ring-1 transition-colors",
              "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-500",
              option === value
                ? "bg-inverse text-on-inverse ring-inverse"
                : "text-ink-600 ring-line hover:bg-tint/60 hover:text-brand-700 hover:ring-brand-300",
            )}
          >
            {Icon && <Icon aria-hidden="true" className="size-4" />}
            {name}
          </button>
        ))}
      </div>
    </div>
  );
}
