import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

import { resumePdf } from "./resume";

const JOB =
  "We are hiring a backend developer. You will build REST APIs with Python and FastAPI, " +
  "run services with Docker and keep data in PostgreSQL. 1 year of experience is needed.";

/** Accessibility rules, and nothing wider than the screen. */
async function check(page: Page) {
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
}

test("upload, report, refresh and delete", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("fits a job");
  await check(page);

  // By keyboard, which is also how the file picker is checked to open.
  const picker = page.waitForEvent("filechooser");
  await page.getByRole("button", { name: /Drop a file/ }).press("Enter");
  await (
    await picker
  ).setFiles({
    name: "resume.pdf",
    mimeType: "application/pdf",
    buffer: resumePdf(),
  });
  await page.getByLabel("Job title").fill("Backend Developer");
  await page.getByLabel("Job description").fill(JOB);
  await page.getByRole("button", { name: "Analyze resume" }).click();

  const report = page.getByRole("heading", { name: "Job match" });
  await expect(report).toBeVisible({ timeout: 60_000 });
  await expect(page.getByRole("list", { name: "Missing skills" })).toContainText("Docker");
  // The run has no model key, so the report has to say so.
  await expect(page.getByText("This report has no AI advice.")).toBeVisible();
  await check(page);

  await page.reload();
  await expect(report).toBeVisible();

  await page.getByRole("link", { name: "History" }).click();
  await expect(page.getByRole("link", { name: /Backend Developer/ })).toBeVisible();
  await check(page);

  await page.getByRole("button", { name: "Delete Backend Developer" }).press("Enter");
  await page.getByRole("button", { name: "Confirm delete" }).press("Enter");
  await expect(page.getByText("Nothing yet.")).toBeVisible();
});
