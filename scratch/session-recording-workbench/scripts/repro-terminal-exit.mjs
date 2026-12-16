/**
 * Reproduce code-server integrated terminal exiting immediately (exit code 1).
 *
 *   node repro-terminal-exit.mjs [baseUrl]
 */
import { chromium } from "playwright";
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const outDir = join(__dirname, "artifacts");
mkdirSync(outDir, { recursive: true });

const baseUrl =
  process.argv[2] ||
  "https://codeserver-tlog-workbench-images.apps.ocp22.stormshift.coe.muc.redhat.com/codeserver/?folder=/opt/app-root/src";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function dismissWalkthrough(page) {
  for (const label of ["Mark Done", "Got it", "Next Section"]) {
    const btn = page.getByRole("button", { name: label });
    if (await btn.count()) {
      await btn.first().click({ timeout: 2000 }).catch(() => {});
      await sleep(400);
    }
  }
  await page.keyboard.press("Escape");
  await sleep(200);
  await page.keyboard.press("Escape");
  await sleep(200);
}

async function runPaletteCommand(page, query) {
  await page.keyboard.press("F1");
  await sleep(700);
  const input = page.locator(".quick-input-widget input").first();
  await input.waitFor({ state: "visible", timeout: 15000 });
  await input.fill("");
  await input.type(query, { delay: 20 });
  await sleep(1000);
  await page.screenshot({
    path: join(outDir, `palette-${query.replace(/[^a-z0-9]+/gi, "-").slice(0, 40)}.png`),
    fullPage: true,
  });
  const rows = await page.locator(".quick-input-list .monaco-list-row").allTextContents();
  console.log("palette query=", query, "rows=", JSON.stringify(rows.slice(0, 8)));
  if (!rows.length || /no matching/i.test(rows.join(" "))) {
    await page.keyboard.press("Escape");
    return false;
  }
  await page.keyboard.press("Enter");
  await sleep(1500);
  return true;
}

async function clickTerminalMenu(page) {
  // Menubar: Terminal → New Terminal
  const terminalMenu = page.locator('.menubar-menu-button[aria-label="Terminal"], .menubar-menu-title', {
    hasText: "Terminal",
  });
  if (await terminalMenu.count()) {
    await terminalMenu.first().click();
    await sleep(500);
    const item = page.getByRole("menuitem", { name: /New Terminal/i });
    if (await item.count()) {
      await item.first().click();
      return true;
    }
  }
  // Activity bar / panel toggle
  const panel = page.locator('a[aria-label*="Panel"], .codicon-terminal, [aria-label="Terminal"]');
  if (await panel.count()) {
    await panel.first().click().catch(() => {});
    await sleep(800);
  }
  return false;
}

async function main() {
  const browser = await chromium.launch({
    headless: true,
    args: ["--ignore-certificate-errors"],
  });
  const context = await browser.newContext({
    ignoreHTTPSErrors: true,
    viewport: { width: 1400, height: 900 },
  });
  const page = await context.newPage();
  page.setDefaultTimeout(60000);

  console.log("goto", baseUrl);
  await page.goto(baseUrl, { waitUntil: "domcontentloaded" });
  await page.waitForSelector(".monaco-workbench", { timeout: 120000 });
  await sleep(5000);
  await dismissWalkthrough(page);
  await page.screenshot({ path: join(outDir, "01-workbench.png"), fullPage: true });

  // Try several ways to open a terminal
  let opened = false;
  await page.keyboard.press("Control+Backquote");
  await sleep(1500);
  if ((await page.locator(".xterm, .terminal-wrapper, #terminal").count()) > 0) {
    opened = true;
    console.log("opened via Control+Backquote");
  }

  if (!opened) {
    for (const q of [
      "View: Toggle Terminal",
      "Terminal: Create New Terminal",
      "create new terminal",
      "toggle terminal",
    ]) {
      if (await runPaletteCommand(page, q)) {
        opened = true;
        console.log("opened via palette:", q);
        break;
      }
    }
  }

  if (!opened) {
    opened = await clickTerminalMenu(page);
    console.log("menu open=", opened);
  }

  await page.screenshot({ path: join(outDir, "02-after-open.png"), fullPage: true });

  const deadline = Date.now() + 25000;
  let sawXterm = false;
  let exitText = null;
  while (Date.now() < deadline) {
    const xterm = await page.locator(".xterm").count();
    if (xterm > 0) {
      if (!sawXterm) {
        sawXterm = true;
        console.log("xterm count", xterm);
        await page.screenshot({ path: join(outDir, "03-xterm.png"), fullPage: true });
      }
    }
    const bodyText = await page.locator("body").innerText();
    const m = bodyText.match(/exit code\s*\d+/i);
    if (m) {
      exitText = m[0];
      console.log("found", exitText);
      break;
    }
    // VS Code sometimes puts it only in tab title attribute
    const titled = page.locator("[title*='exit code' i], [aria-label*='exit code' i]");
    if (await titled.count()) {
      exitText =
        (await titled.first().getAttribute("title")) ||
        (await titled.first().getAttribute("aria-label"));
      console.log("found attr", exitText);
      break;
    }
    await sleep(700);
  }

  // Keep creating terminals briefly — exit is often visible on the tab after death
  for (let i = 0; i < 3 && !exitText; i++) {
    await page.keyboard.press("Control+Shift+Backquote");
    await sleep(2000);
    const bodyText = await page.locator("body").innerText();
    const m = bodyText.match(/exit code\s*\d+/i);
    if (m) exitText = m[0];
    const titled = page.locator("[title*='exit code' i], [aria-label*='exit code' i]");
    if (await titled.count()) {
      exitText =
        (await titled.first().getAttribute("title")) ||
        (await titled.first().getAttribute("aria-label"));
    }
  }

  await page.screenshot({ path: join(outDir, "04-final.png"), fullPage: true });
  const html = await page.content();
  const exitMentions = [...html.matchAll(/exit code[^<"']{0,60}/gi)].map((x) => x[0]);
  const panelHtml = await page.locator(".pane-body, .terminal-outer-container, #workbench\\.panel\\.terminal").count();

  const result = { baseUrl, opened, sawXterm, exitText, exitMentions, panelHtml };
  writeFileSync(join(outDir, "result.json"), JSON.stringify(result, null, 2));
  console.log(JSON.stringify(result, null, 2));

  await browser.close();
  if (exitText && /exit code\s*:?\s*1/i.test(exitText)) process.exit(0);
  process.exit(sawXterm ? 2 : 3);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
