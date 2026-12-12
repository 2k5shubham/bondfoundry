import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    host: true,
    proxy: {
      // Proxy everything API-shaped at the BondFoundry agent service.
      "^/(auth|chat|sessions|approvals|tenants|portfolios|policy|status|audit|instruments|positions|trades|curves|actors|mcp|healthz)(/|$)|^/eval/": {
        target: "http://localhost:9000",
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: "dist",
    sourcemap: true,
  },
});
