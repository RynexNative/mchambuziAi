import { createContext } from "react";
import type { UiLanguage } from "./languages";
import type { Messages } from "./messages/en";

export interface LanguageContextValue {
  language: UiLanguage;
  messages: Messages;
  setLanguage: (language: UiLanguage) => void;
}

export const LanguageContext = createContext<LanguageContextValue | null>(null);
