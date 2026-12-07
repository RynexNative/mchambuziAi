import { useContext } from "react";
import { LanguageContext, type LanguageContextValue } from "./language-context";

/** Current language, its messages and the setter. Must be used inside `LanguageProvider`. */
export function useLanguage(): LanguageContextValue {
  const value = useContext(LanguageContext);
  if (value === null) {
    throw new Error("useLanguage must be used inside <LanguageProvider>");
  }
  return value;
}

/** Shortcut for components that only read text. */
export function useMessages() {
  return useLanguage().messages;
}
