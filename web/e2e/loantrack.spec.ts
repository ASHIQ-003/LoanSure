import { test, expect } from "@playwright/test";
import path from "node:path";

const SHOTS = path.resolve(__dirname, "../../reports/phase15/screenshots");

test("Complete LoanTrack E2E Journeys: Official, Beneficiary, and Adjudicator", async ({ page }) => {
  // 1. Official signs in, seeds demo, filters/paginates, reviews & records decision
  await page.goto("/");
  await page.screenshot({ path: path.join(SHOTS, "01_login_desktop.png") });
  await page.getByRole("button", { name: /Verification Official/i }).click();
  await expect(page).toHaveURL(/\/official/);

  await page.getByRole("button", { name: /Load Fictional Demo/i }).click();
  await expect(page.getByText("DEMO-DOC-01")).toBeVisible({ timeout: 15_000 });
  await page.screenshot({ path: path.join(SHOTS, "02_official_dashboard.png") });

  // Open first assessment detail
  await page.locator("table").getByRole("link", { name: /Review/i }).first().click();
  await expect(page.getByText(/Original Submitted Evidence/i)).toBeVisible();
  await page.fill("#decision-reason", "Verified against approved tailoring plan in E2E acceptance.");
  await page.getByRole("button", { name: /Record Decision/i }).click();
  await page.getByRole("button", { name: /^Confirm$/i }).click();
  await expect(page.getByText(/Append-Only Human Audit History/i)).toBeVisible();
  await page.screenshot({ path: path.join(SHOTS, "03_official_assessment_detail.png") });

  // Sign out
  await page.getByRole("button", { name: /Sign out/i }).click();
  await expect(page).toHaveURL("/");

  // 2. Beneficiary signs in, checks mobile & desktop layout, uploads invoice, submits response, signs out
  await page.getByRole("button", { name: /Beneficiary Portal/i }).click();
  await expect(page).toHaveURL(/\/beneficiary/);
  await expect(page.getByText(/Tailoring business/i)).toBeVisible();

  // Mobile viewport check
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: path.join(SHOTS, "04_beneficiary_mobile.png") });
  await page.setViewportSize({ width: 1280, height: 800 });

  // Upload invoice image
  const sampleImg = path.resolve(__dirname, "../../ml/data/test_invoice.png");
  await page.setInputFiles("#invoice-file", sampleImg);
  await page.getByRole("button", { name: /Submit Evidence/i }).click();
  await expect(page.getByText(/Submission Recorded/i)).toBeVisible({ timeout: 30_000 });

  // Submit additional explanation
  await page.fill("#resp-notes", "E2E supporting explanation for tailoring equipment.");
  await page.getByRole("button", { name: /Submit Response/i }).click();
  await expect(page.getByText(/Additional evidence recorded/i)).toBeVisible();
  await page.screenshot({ path: path.join(SHOTS, "05_beneficiary_uploaded.png") });

  await page.getByRole("button", { name: /Sign out/i }).click();
  await expect(page).toHaveURL("/");

  // 3. Adjudicator signs in, creates annotation, second-reviews, adjudicates
  await page.getByRole("button", { name: /Senior Adjudicator/i }).click();
  await expect(page).toHaveURL(/\/official/);
  await page.getByRole("link", { name: /Gold Annotation Queue/i }).click();
  await expect(page).toHaveURL(/\/annotations/);

  await page.fill("#ann-desc", "Overlock stitching machine 4-thread E2E");
  await page.getByRole("button", { name: /Save Gold Annotation/i }).click();
  await expect(page.getByText("Overlock stitching machine 4-thread E2E").first()).toBeVisible();
  await page.getByRole("button", { name: /Confirm 2nd Review/i }).first().click();
  await page.getByRole("button", { name: /Adjudicate Final Gold Label/i }).first().click();
  await expect(page.getByText("ADJUDICATED").first()).toBeVisible();
  await page.screenshot({ path: path.join(SHOTS, "06_adjudicator_annotations.png") });
});
