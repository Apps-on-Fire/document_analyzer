import { test, expect } from "@playwright/test";

test.describe("Frontend Health", () => {
  test("homepage loads successfully", async ({ page }) => {
    const response = await page.goto("/");
    expect(response?.status()).toBe(200);
  });

  test("page has NextLex branding", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "NextLex" })).toBeVisible();
  });

  test("page has search form", async ({ page }) => {
    await page.goto("/");
    const textarea = page.locator("textarea");
    await expect(textarea).toBeVisible();
  });

  test("page has submit button", async ({ page }) => {
    await page.goto("/");
    const submitButton = page.locator(
      'button[type="submit"], button:has-text("Search"), button:has-text("Ask"), button:has-text("Submit")',
    );
    await expect(submitButton.first()).toBeVisible();
  });
});
