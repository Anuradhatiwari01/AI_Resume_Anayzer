import { defineConfig, devices } from "@playwright/test";

const API = "http://127.0.0.1:8765";
const WEB = "http://127.0.0.1:5176";
const windows = process.platform === "win32";
const python = process.env.PYTHON ?? (windows ? ".venv\\Scripts\\python.exe" : ".venv/bin/python");
// Windows already has Edge, so no browser has to be downloaded there.
const channel = windows ? "msedge" : undefined;

export default defineConfig({
  testDir: "e2e",
  forbidOnly: !!process.env.CI,
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"], channel } },
    { name: "phone", use: { ...devices["Pixel 7"], channel } },
  ],
  use: { baseURL: WEB, trace: "retain-on-failure" },
  // Its own ports, so a running dev server is left alone.
  webServer: [
    {
      command: `${python} -m alembic upgrade head && ${python} -m uvicorn app.main:app --port 8765`,
      cwd: "../backend",
      url: `${API}/api/v1/health`,
      // Never spend real model calls in a test. Repeated runs must not hit the daily limit.
      env: { LLM_ENABLED: "false", UPLOADS_PER_DAY: "1000000" },
      timeout: 120_000,
    },
    {
      command: "npm run build && npx vite preview --host 127.0.0.1 --port 5176 --strictPort",
      url: WEB,
      env: { API_URL: API },
      timeout: 120_000,
    },
  ],
});
