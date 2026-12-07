/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Base URL of the Chanzo API, inlined at build time. */
  readonly VITE_API_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
