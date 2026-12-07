import { useEffect, useMemo, useState, type ReactNode } from "react";
import { LanguageContext } from "./language-context";
import { messagesFor } from "./languages";
import { readStoredLanguage, storeLanguage } from "./storage";

/** Holds the interface language, remembers it, and keeps `<html lang>` in step. */
export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguage] = useState(readStoredLanguage);

  useEffect(() => {
    storeLanguage(language);
    document.documentElement.lang = language;
  }, [language]);

  const value = useMemo(
    () => ({ language, messages: messagesFor(language), setLanguage }),
    [language],
  );
  return <LanguageContext value={value}>{children}</LanguageContext>;
}
