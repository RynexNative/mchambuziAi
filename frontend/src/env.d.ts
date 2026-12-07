/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Base URL of the API, inlined at build time. */
  readonly VITE_API_URL?: string;
  /** Where "Request a demo" sends its email. The demo form is hidden when empty. */
  readonly VITE_CONTACT_EMAIL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
