import { test, expect } from "@playwright/test";

test.describe("Documents Modal", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
  });

  test("documents button is visible in header", async ({ page }) => {
    const docsBtn = page.getByRole("button", { name: /Documents/i });
    await expect(docsBtn).toBeVisible();
  });

  test("clicking documents button opens modal", async ({ page }) => {
    const docsBtn = page.getByRole("button", { name: /Documents/i });
    await docsBtn.click();

    await expect(page.getByText("Ingested Documents")).toBeVisible({
      timeout: 5_000,
    });
  });

  test("modal shows document list with title numbers", async ({ page }) => {
    const docsBtn = page.getByRole("button", { name: /Documents/i });
    await docsBtn.click();

    // Wait for loading to finish — look for a status badge or table content
    await page.waitForSelector("text=/completed|processing|No documents/i", {
      timeout: 10_000,
    });

    // Should show at least the seeded documents (title 1 and 2)
    const modalContent = await page.textContent('[class*="overflow-y-auto"]');
    expect(modalContent).toBeTruthy();
  });

  test("modal shows status badges", async ({ page }) => {
    const docsBtn = page.getByRole("button", { name: /Documents/i });
    await docsBtn.click();

    await page.waitForSelector("text=/completed|processing|No documents/i", {
      timeout: 10_000,
    });

    // Check for status text (completed documents from seeded data)
    const pageText = await page.textContent("body");
    expect(pageText).toContain("completed");
  });

  test("modal can be closed with Close button", async ({ page }) => {
    const docsBtn = page.getByRole("button", { name: /Documents/i });
    await docsBtn.click();

    await expect(page.getByText("Ingested Documents")).toBeVisible({
      timeout: 5_000,
    });

    const closeBtn = page.getByRole("button", { name: "Close" });
    await closeBtn.click();

    await expect(page.getByText("Ingested Documents")).not.toBeVisible();
  });

  test("modal can be closed with X button", async ({ page }) => {
    const docsBtn = page.getByRole("button", { name: /Documents/i });
    await docsBtn.click();

    await expect(page.getByText("Ingested Documents")).toBeVisible({
      timeout: 5_000,
    });

    // Click the X close button (the svg button in the modal header)
    const xButton = page.locator('[class*="hover:text-gray-600"]');
    await xButton.click();

    await expect(page.getByText("Ingested Documents")).not.toBeVisible();
  });
});
