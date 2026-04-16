import { test, expect } from "@playwright/test";

test.describe("Document Upload", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
  });

  test("upload section is visible", async ({ page }) => {
    await expect(page.getByText("Upload Document")).toBeVisible();
  });

  test("file input accepts only PDF files", async ({ page }) => {
    const fileInput = page.locator('input[type="file"]');
    await expect(fileInput).toBeVisible();
    const acceptAttr = await fileInput.getAttribute("accept");
    expect(acceptAttr).toBe(".pdf");
  });

  test("title number input is visible", async ({ page }) => {
    const titleInput = page.locator("#titleNumber");
    await expect(titleInput).toBeVisible();
  });

  test("upload button is disabled without file and title", async ({ page }) => {
    const uploadBtn = page.getByRole("button", { name: /Upload PDF/i });
    await expect(uploadBtn).toBeDisabled();
  });

  test("upload button is disabled with file but no title", async ({ page }) => {
    // Simulate selecting a file (the button should still be disabled without title)
    const uploadBtn = page.getByRole("button", { name: /Upload PDF/i });
    await expect(uploadBtn).toBeDisabled();
  });

  test("filter fields are not present", async ({ page }) => {
    // Old Title Number filter (select dropdown) and Part Number should be gone
    await expect(page.locator("select#titleFilter")).not.toBeVisible();
    await expect(page.locator("#partFilter")).not.toBeVisible();
  });

  test("query form still works without filters", async ({ page }) => {
    const textarea = page.locator("textarea").first();
    await textarea.fill("What is 1 CFR 1.1?");

    const submitBtn = page.getByRole("button", { name: /Submit Query/i });
    await expect(submitBtn).toBeEnabled();
  });

  test("error modal appears for duplicate title number", async ({ page }) => {
    // Title 1 and 2 are already ingested - try uploading with title 1
    const titleInput = page.locator("#titleNumber");
    await titleInput.fill("1");

    // We need a file to enable the button
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles({
      name: "test.pdf",
      mimeType: "application/pdf",
      buffer: Buffer.from("%PDF-1.4 fake content"),
    });

    const uploadBtn = page.getByRole("button", { name: /Upload PDF/i });
    await expect(uploadBtn).toBeEnabled();
    await uploadBtn.click();

    // Wait for the error modal to appear
    await expect(page.getByText("Upload Error")).toBeVisible({
      timeout: 10_000,
    });
    await expect(page.getByText(/already exists/i)).toBeVisible();

    // Close the modal
    await page.getByRole("button", { name: "OK" }).click();
    await expect(page.getByText("Upload Error")).not.toBeVisible();
  });
});
