/** Public, browser-safe configuration. Values are inlined at build time by Vite. */
export const config = {
  apiBaseUrl: import.meta.env.VITE_API_URL ?? "http://localhost:8000",
} as const;
