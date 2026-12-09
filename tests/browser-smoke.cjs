const { spawn } = require("child_process");
const http = require("http");
const { chromium, firefox, webkit, devices } = require("playwright");

const browserName = process.argv[2] || "chromium";
const deviceName = process.argv[3] || "desktop";
const engines = { chromium, firefox, webkit };
const engine = engines[browserName];
if (!engine) throw new Error("Unsupported browser engine: " + browserName);
const profiles = { iphone: devices["iPhone 13"], ipad: devices["iPad (gen 7)"], android: devices["Pixel 7"] };
if (deviceName !== "desktop" && !profiles[deviceName]) throw new Error("Unsupported device profile: " + deviceName);

function waitForServer(child, attempts) {
  return new Promise((resolve, reject) => {
    let remaining = attempts;
    const retry = () => {
      if (child.exitCode !== null) return reject(new Error("Python server exited early"));
      if (--remaining <= 0) return reject(new Error("Local app did not start"));
      setTimeout(check, 400);
    };
    const check = () => {
      const req = http.get("http://127.0.0.1:8765/", res => {
        res.resume();
        if (res.statusCode === 200) resolve(); else retry();
      });
      req.on("error", retry);
    };
    check();
  });
}

(async () => {
  const server = spawn("python", ["app.py"], { stdio: "ignore" });
  let browser, context;
  try {
    await waitForServer(server, 30);
    browser = await engine.launch({ headless: true });
    const mobile = deviceName !== "desktop";
    const options = mobile
      ? Object.assign({}, profiles[deviceName], { isMobile: true, hasTouch: true, serviceWorkers: "allow" })
      : { viewport: { width: 320, height: 720 }, serviceWorkers: "allow" };
    context = await browser.newContext(options);
    const page = await context.newPage();
    const external = [];
    page.on("request", req => {
      if (!req.url().startsWith("http://127.0.0.1:8765/")) external.push(req.url());
    });
    await page.goto("http://127.0.0.1:8765/", { waitUntil: "load" });
    if (await page.title() !== "Pavlodar Learn AI") throw new Error("Page title mismatch");
    await page.evaluate(() => navigator.serviceWorker.ready);
    await page.waitForFunction(() => !!navigator.serviceWorker.controller, null, { timeout: 10000 });
    if (!(await page.evaluate(() => !!window.PavlodarTutor))) throw new Error("Local tutor core was not loaded");
    await page.locator("#task").fill("25 + 17");
    await page.locator("#answer").fill("42");
    if (mobile) await page.locator("#check").tap(); else await page.locator("#check").click();
    await page.locator("#result.correct").waitFor({ timeout: 3000 });
    if (!(await page.locator("#result").innerText()).includes("Верно")) throw new Error("Correct feedback missing");
    await page.locator("#language").selectOption("kk");
    if (!(await page.locator("#subtitle").innerText()).includes("Интернетсіз")) throw new Error("Kazakh switch failed");
    await page.locator("#task").fill("2 + 2");
    await page.locator("#answer").fill("5");
    if (mobile) await page.locator("#check").tap(); else await page.locator("#check").click();
    await page.locator("#result.incorrect").waitFor({ timeout: 3000 });
    if ((await page.locator("#result").innerText()).includes("4")) throw new Error("Wrong-answer response reveals solution");
    if (external.length) throw new Error("Unexpected external requests: " + external.join(", "));
    const metrics = await page.evaluate(() => ({ width: innerWidth, scrollWidth: document.documentElement.scrollWidth }));
    if (metrics.scrollWidth > metrics.width) throw new Error("Horizontal overflow at " + metrics.width + "px");
    await context.setOffline(true);
    await page.reload({ waitUntil: "load" });
    if (!(await page.locator("#check").isVisible())) throw new Error("Cached app shell did not load offline");
    await page.locator("#task").fill("8 * 7");
    await page.locator("#answer").fill("56");
    if (mobile) await page.locator("#check").tap(); else await page.locator("#check").click();
    await page.locator("#result.correct").waitFor({ timeout: 3000 });
    console.log("PASS browser=" + browserName + " device=" + deviceName + " offline=PWA viewport=" + metrics.width);
  } finally {
    if (context) await context.close();
    if (browser) await browser.close();
    server.kill();
  }
})().catch(error => { console.error(error); process.exit(1); });
