import { test, expect } from "@playwright/test";

test.describe("Feedback Flow", () => {
  test("feedback buttons appear after a query result", async ({ page }) => {
    await page.goto("/");

    const textarea = page.locator("textarea");
    await textarea.fill("What is the purpose of 2 CFR 25.100?");

    const submitBtn = page.locator(
      'button[type="submit"], button:has-text("Search"), button:has-text("Ask"), button:has-text("Submit")',
    );
    await submitBtn.first().click();

    // Wait for result to load
    await page.waitForSelector("text=/success|insufficient/i", {
      timeout: 45_000,
    });

    // Look for feedback elements (thumbs up/down or Yes/No or similar)
    const feedbackArea = page.locator(
      'button:has-text("Yes"), button:has-text("No"), button:has-text("Useful"), button:has-text("Not"), [aria-label*="thumb"], [aria-label*="feedback"]',
    );

    // There should be at least one feedback-related button
    const count = await feedbackArea.count();
    expect(count).toBeGreaterThanOrEqual(1);
  });
});
