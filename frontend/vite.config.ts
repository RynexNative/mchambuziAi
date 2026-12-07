import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  // The dev server forwards /api to the API, so no CORS setup is needed while developing.
  // API_HOST_PORT comes from the repository's root .env (the same one Docker Compose reads).
  const rootEnv = loadEnv(mode, "..", "");
  const apiTarget = `http://localhost:${rootEnv.API_HOST_PORT || "8000"}`;
  return {
    plugins: [react(), tailwindcss()],
    server: {
      proxy: {
        "/api": { target: apiTarget, rewrite: (path) => path.replace(/^\/api/, "") },
      },
    },
  };
});
