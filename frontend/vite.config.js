import path from "node:path";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

/** Vite build and dev-server configuration; /api is proxied to FastAPI during development. */
export default defineConfig({
  plugins: [react()],
  resolve: { alias: { "@": path.resolve(import.meta.dirname, "src") } },
  server: {
    proxy: {
      "/api": { target: "http://localhost:8000", rewrite: (url) => url.replace(/^\/api/, "") },
    },
  },
});
