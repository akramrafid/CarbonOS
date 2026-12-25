import { defineConfig, devices } from "@playwright/test";

// Test-only signing secret for the local e2e API; never used outside this config.
export const E2E_JWT_SECRET = "e2e-only-secret-not-for-production-0123456789";
const EXECUTABLE_PATH = process.env.CHROMIUM_EXEC_PATH || undefined;
// Phase 03 QA workflow: Firefox and WebKit run a representative subset (WebKit is not Safari).
const CROSS_BROWSER = process.env.QA_CROSS_BROWSER === "1";
const CROSS_BROWSER_SPECS = /(phase03-workspace|p02-accounting|phase01a-smoke|esg-demo-session|esg-demo-failures|bill-intake-wizard|phase03r-evidence-preview|p(0[3-9]|10)-[a-z0-9-]+)\.spec\.ts$/;

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  reporter: [["html", { outputFolder: "docs/qa/playwright-report", open: "never" }], ["line"]],
  use: {
    ...(EXECUTABLE_PATH ? { launchOptions: { executablePath: EXECUTABLE_PATH } } : {}),
    baseURL: process.env.BASE_URL ?? "http://127.0.0.1:3000",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "off",
    colorScheme: "light",
    reducedMotion: "no-preference",
  },
  // Next.js App Router + standalone ESG API (SQLite, HS256 test secret).
  // The e2e token hook is enabled only when NEXT_PUBLIC_E2E_TEST_HOOK=true.
  webServer: process.env.BASE_URL ? undefined : [
    {
      command: "npm run dev -- -H 127.0.0.1 -p 3000",
      url: "http://127.0.0.1:3000",
      reuseExistingServer: !process.env.CI,
      env: { NEXT_PUBLIC_FASTAPI_API_URL: "http://127.0.0.1:8100", NEXT_PUBLIC_E2E_TEST_HOOK: "true" },
    },
    {
      // The document reader next to the API, as in a deployment.
      command: `${JSON.stringify(process.env.ESG_PYTHON ?? "python")} -m esg_rag.document_worker & exec ${JSON.stringify(process.env.ESG_PYTHON ?? "python")} -m uvicorn esg_app:app --host 127.0.0.1 --port 8100 --timeout-keep-alive 75`,
      cwd: "inference",
      url: "http://127.0.0.1:8100/readyz",
      reuseExistingServer: !process.env.CI,
      env: {
        DATABASE_URL: "sqlite:///./e2e.sqlite3",
        ESG_AUTH_JWT_SECRET: E2E_JWT_SECRET,
        ESG_ACCESS_MODE: "isolated_demo",
        CHROMA_PERSIST_DIR: "./.e2e_store",
        GEMINI_API_KEY: "",
        ALLOWED_ORIGINS: "http://127.0.0.1:3000,http://localhost:3000",
        ESG_DEMO_SESSION_RATE_LIMIT: "200",
        // Retention on (test uploads dir only) so the Evidence Vault preview is exercised end to end.
        ESG_RETAIN_SOURCE_DOCUMENTS: "true",
        ESG_UPLOADS_DIR: "./.e2e_uploads",
        TRANSFORMERS_NO_TF: "1",
        USE_TF: "0",
        HF_HUB_OFFLINE: "1",
      },
    },
  ],
  projects: [
    { name: "desktop-chromium", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } },
    { name: "tablet-chromium", use: { ...devices["Desktop Chrome"], viewport: { width: 1024, height: 900 } } },
    { name: "mobile-chromium", use: { ...devices["Pixel 5"] } },
    ...(CROSS_BROWSER
      ? [
          { name: "desktop-firefox", testMatch: CROSS_BROWSER_SPECS, use: { ...devices["Desktop Firefox"], viewport: { width: 1440, height: 900 } } },
          { name: "desktop-webkit", testMatch: CROSS_BROWSER_SPECS, use: { ...devices["Desktop Safari"], viewport: { width: 1440, height: 900 } } },
          { name: "mobile-webkit", testMatch: CROSS_BROWSER_SPECS, use: { ...devices["iPhone 13"] } },
        ]
      : []),
  ],
});
