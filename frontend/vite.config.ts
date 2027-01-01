import path from "node:path";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import type { ProxyOptions } from "vite";
import { defineConfig } from "vitest/config";

const apiTarget = process.env.VITE_API_PROXY_TARGET ?? "http://127.0.0.1:8000";

function apiProxy(): ProxyOptions {
  return {
    target: apiTarget,
    changeOrigin: true,
    bypass(req) {
      const accept = req.headers.accept ?? "";
      if (accept.includes("text/html")) {
        return "/index.html";
      }
      return undefined;
    },
  };
}

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      "@": path.resolve(import.meta.dirname, "./src"),
    },
  },
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      "/health": apiProxy(),
      "/system": apiProxy(),
      "/ingestion": apiProxy(),
      "/canonicalization": apiProxy(),
      "/matching-rule-versions": apiProxy(),
      "/matching-runs": apiProxy(),
      "/exceptions": apiProxy(),
      "/comparisons": apiProxy(),
      "/stage-outcomes": apiProxy(),
      "/technical-conditions": apiProxy(),
      "/openapi.json": apiProxy(),
      "/docs": apiProxy(),
      "/redoc": apiProxy(),
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: "./src/test/setup.ts",
    globals: true,
  },
});
