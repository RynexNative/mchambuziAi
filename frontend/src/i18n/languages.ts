import { en, type Messages } from "./messages/en";
import { sw } from "./messages/sw";

/** Languages of the interface (not of documents: those also have "mixed"). */
export type UiLanguage = "en" | "sw";

export const UI_LANGUAGES: readonly UiLanguage[] = ["en", "sw"];
export const DEFAULT_LANGUAGE: UiLanguage = "en";

const MESSAGES: Record<UiLanguage, Messages> = { en, sw };

export function isUiLanguage(value: unknown): value is UiLanguage {
  return typeof value === "string" && (UI_LANGUAGES as readonly string[]).includes(value);
}

export function messagesFor(language: UiLanguage): Messages {
  return MESSAGES[language];
}
