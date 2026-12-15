import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// L'interface compilée est servie par le serveur Python (src/acastrat/app/static), sans aucune ressource externe (ADR-008).
export default defineConfig({
  plugins: [react(), tailwindcss()],
  build: {
    outDir: "../src/acastrat/app/static",
    emptyOutDir: true,
    assetsInlineLimit: 0,
  },
  server: {
    proxy: { "/api": "http://127.0.0.1:8000", "/ping": "http://127.0.0.1:8000" },
  },
});
