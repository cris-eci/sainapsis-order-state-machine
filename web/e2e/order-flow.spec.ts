import { expect, test } from "@playwright/test";

test("create order starts in Pending", async ({ page }) => {
  const sku = `e2e-sku-${Date.now()}`;

  await page.goto("/orders/new");
  await page.getByLabel("Product IDs").fill(sku);
  await page.getByLabel("Amount").fill("42.50");
  await page.getByRole("button", { name: "Create order" }).click();

  await expect(page).toHaveURL(/\/orders\//);
  await expect(page.getByText("Pending").first()).toBeVisible();
  await expect(page.getByText(sku)).toBeVisible();
});

test("valid transition updates state and timeline", async ({ page }) => {
  const sku = `e2e-valid-${Date.now()}`;

  await page.goto("/orders/new");
  await page.getByLabel("Product IDs").fill(sku);
  await page.getByLabel("Amount").fill("99.50");
  await page.getByRole("button", { name: "Create order" }).click();

  await expect(page).toHaveURL(/\/orders\//);

  await page.getByLabel("Event").selectOption({ label: /noVerificationNeeded/ });
  await page.getByRole("button", { name: "Apply event" }).click();

  await expect(page.getByText("PendingPayment").first()).toBeVisible();
  await expect(page.getByText("noVerificationNeeded")).toBeVisible();
  await expect(page.getByText("Version 1")).toBeVisible();
});

test("invalid transition returns 409", async ({ request }) => {
  const create = await request.post("http://127.0.0.1:8000/orders", {
    data: {
      product_ids: [`e2e-invalid-${Date.now()}`],
      amount: 12.34,
    },
  });
  expect(create.ok()).toBeTruthy();

  const order = (await create.json()) as { id: string };
  const invalid = await request.post(
    `http://127.0.0.1:8000/orders/${order.id}/events`,
    {
      data: {
        event: "itemDispatched",
        metadata: { source: "e2e" },
      },
    },
  );

  expect(invalid.status()).toBe(409);
  const body = (await invalid.json()) as { error?: string };
  expect(body.error).toBe("invalid_transition");
});
