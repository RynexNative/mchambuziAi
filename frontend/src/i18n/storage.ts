import { DEFAULT_LANGUAGE, isUiLanguage, type UiLanguage } from "./languages";

const STORAGE_KEY = "ui-language";

/** The language chosen on an earlier visit, or the default. */
export function readStoredLanguage(): UiLanguage {
  try {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    return isUiLanguage(stored) ? stored : DEFAULT_LANGUAGE;
  } catch {
    return DEFAULT_LANGUAGE; // storage blocked (private mode, strict settings)
  }
}

export function storeLanguage(language: UiLanguage): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, language);
  } catch {
    // Not remembering the choice is acceptable; the UI still switches.
  }
}
