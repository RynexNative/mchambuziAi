/** Public, browser-safe configuration. Values are inlined at build time by Vite. */
export const config = {
  // In development the Vite server proxies /api to the API (see vite.config.ts).
  apiBaseUrl:
    import.meta.env.VITE_API_URL || (import.meta.env.DEV ? "/api" : "http://localhost:8000"),
  contactEmail: import.meta.env.VITE_CONTACT_EMAIL?.trim() ?? "",
  maxUploadMb: Number(import.meta.env.VITE_MAX_UPLOAD_MB) || 50,
} as const;
