import { expect, test } from "@playwright/test";

test.describe("app shell", () => {
  test("shows product title", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { level: 1, name: "Market Anomaly Detection" })).toBeVisible();
  });
});
