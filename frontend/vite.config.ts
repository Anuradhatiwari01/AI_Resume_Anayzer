import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { loadEnv } from "vite";
import { defineConfig } from "vitest/config";

export default defineConfig(({ mode }) => {
  const { API_URL = "http://localhost:8000" } = loadEnv(mode, ".", "API_");
  return {
    plugins: [react(), tailwindcss()],
    server: {
      proxy: { "/api": API_URL },
    },
    test: {
      environment: "jsdom",
      setupFiles: "./src/test-setup.ts",
      include: ["src/**/*.test.{ts,tsx}"],
    },
  };
});
