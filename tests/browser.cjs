// Optional, against a fresh local demo database only.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  try {
    const page = await browser.newPage({
      viewport: { width: 1440, height: 1060 },
      reducedMotion: "reduce",
    });
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    const btn = (name) =>
      page.getByRole("button", { name, exact: true }).click();
    const check = (s) =>
      page
        .getByText(s, { exact: false })
        .filter({ visible: true })
        .first()
        .waitFor();
    const shot = async (name) => {
      await page.waitForFunction(
        () => !document.querySelector("#toast").textContent,
      );
      await page.screenshot({ fullPage: true, path: "docs/" + name + ".png" });
    };
    page.setDefaultTimeout(8500);
    await page.goto(process.env.SIGNAL_URL || "http://127.0.0.1:8000");
    await check("Northstar Studio");
    await shot("workbench");
    await btn("Run investigation");
    await check("Investigate the integration");
    await page
      .locator("#recommendation summary")
      .filter({ hasText: "Customer draft" })
      .click();
    await check("redacted request ID");
    await page.locator('button[data-id="auth#rotation"]').click();
    await check("Never request credentials");
    await btn("Close");
    await btn("Planned pause");
    await btn("Run investigation");
    await check("Schedule a usage check");
    await check("Sep 22");
    await btn("Unknown cause");
    await btn("Run investigation");
    await check("Request human review");
    await btn("Compare");
    await btn("Run all three");
    await check("Three investigations complete");
    await shot("comparison");
    await btn("Workbench");
    await btn("Failed integration");
    await btn("Edit signals");
    await page.locator("input[name=pause_until]").fill("2026-09-21");
    await btn("Save signals");
    await check("Evidence changed");
    await btn("Run investigation");
    await check("Reconcile conflicting evidence");
    await btn("Reject");
    await check("Rejected · No task created");
    await btn("Planned pause");
    await btn("Edit");
    await page.locator("#instruction").selectOption("2");
    await btn("Apply edit");
    await btn("Approve task");
    await check("Open CRM task");
    await btn("Run investigation");
    await check("Follow the open task");
    await btn("Evaluation");
    await check("Cases passed");
    await btn("Workbench");
    await page.setViewportSize({ width: 390, height: 844 });
    await btn("Unknown cause");
    assert.equal(
      await page.evaluate(() => document.documentElement.scrollWidth),
      390,
    );
    await shot("mobile");
    await btn("Account queue");
    await page.locator("#search").fill("cobalt");
    await page.locator(".queue .account").click();
    await check("Cobalt Works");
    assert.deepEqual(errors, []);
    console.log(
      "Desktop, comparison, evidence edits, reviews, evaluation and mobile passed.",
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
