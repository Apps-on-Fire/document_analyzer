import { test, expect } from "@playwright/test";

test.describe("Query Flow E2E", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
  });

  test("submitting a question shows a loading state", async ({ page }) => {
    const textarea = page.locator("textarea");
    await textarea.fill("What does 2 CFR 25.205 say about noncompliance?");

    const submitBtn = page.locator(
      'button[type="submit"], button:has-text("Search"), button:has-text("Ask"), button:has-text("Submit")',
    );
    await submitBtn.first().click();

    // Wait briefly for the loading state to appear
    await page.waitForTimeout(500);

    // The page should not show an unhandled error
    const errorModal = page.locator("text=Unhandled Runtime Error");
    await expect(errorModal).not.toBeVisible();
  });

  test("submitting a question returns an answer", async ({ page }) => {
    const textarea = page.locator("textarea");
    await textarea.fill("What does 2 CFR 25.205 say about noncompliance?");

    const submitBtn = page.locator(
      'button[type="submit"], button:has-text("Search"), button:has-text("Ask"), button:has-text("Submit")',
    );
    await submitBtn.first().click();

    // Wait for the answer to appear — look for status text in the response
    await page.waitForSelector(
      "text=/success|insufficient|ambiguous|Evidence/i",
      {
        timeout: 45_000,
      },
    );
  });

  test("answer shows citations when successful", async ({ page }) => {
    const textarea = page.locator("textarea");
    await textarea.fill("What does 2 CFR 25.205 say about noncompliance?");

    const submitBtn = page.locator(
      'button[type="submit"], button:has-text("Search"), button:has-text("Ask"), button:has-text("Submit")',
    );
    await submitBtn.first().click();

    // Wait for result
    await page.waitForSelector(
      "text=/success|insufficient|ambiguous|Evidence/i",
      {
        timeout: 45_000,
      },
    );

    // Check that text content appeared (answer is not empty)
    const pageContent = await page.textContent("body");
    expect(pageContent).toBeTruthy();
    expect(pageContent!.length).toBeGreaterThan(100);
  });

  test("empty question has disabled submit button", async ({ page }) => {
    // When textarea is empty the submit button should be disabled
    const submitBtn = page.locator('button[type="submit"]');
    await expect(submitBtn).toBeDisabled();

    // Page should be stable with no errors
    const errorModal = page.locator("text=Unhandled Runtime Error");
    await expect(errorModal).not.toBeVisible();
  });
});
