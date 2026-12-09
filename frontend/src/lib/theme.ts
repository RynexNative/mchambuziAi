import { useEffect, useSyncExternalStore } from "react";

/** Light, dark, or follow the device. Applies to the signed-in app only. */
export type ThemeChoice = "light" | "dark" | "system";
export const THEME_CHOICES: readonly ThemeChoice[] = ["system", "light", "dark"];

const STORAGE_KEY = "ui-theme"; // also read by public/theme-init.js
const listeners = new Set<() => void>();
let current: ThemeChoice = readStored();

function readStored(): ThemeChoice {
  try {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    return stored === "light" || stored === "dark" ? stored : "system";
  } catch {
    return "system";
  }
}

export function setThemeChoice(choice: ThemeChoice): void {
  current = choice;
  try {
    window.localStorage.setItem(STORAGE_KEY, choice);
  } catch {
    // Not remembering the choice is acceptable; the page still switches.
  }
  listeners.forEach((listener) => listener());
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function useThemeChoice(): ThemeChoice {
  return useSyncExternalStore(subscribe, () => current);
}

/**
 * Keeps `<html data-theme>` in step with the choice (and with the device when the choice is
 * "system") while the app is shown; leaving the app (landing page, login) returns to light.
 */
export function useApplyTheme(): void {
  const choice = useThemeChoice();
  useEffect(() => {
    const root = document.documentElement;
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const apply = () => {
      const dark = choice === "dark" || (choice === "system" && media.matches);
      if (dark) root.dataset.theme = "dark";
      else delete root.dataset.theme;
    };
    apply();
    media.addEventListener("change", apply);
    return () => {
      media.removeEventListener("change", apply);
      delete root.dataset.theme;
    };
  }, [choice]);
}
