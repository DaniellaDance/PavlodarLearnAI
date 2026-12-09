const { spawn } = require("child_process");
const http = require("http");
const { chromium, firefox, webkit, devices } = require("playwright");

const browserName = process.argv[2] || "chromium";
const forceXHR = process.argv[3] === "xhr";
const deviceName = process.argv[4] || "desktop";
const engines = { chromium, firefox, webkit };
const engine = engines[browserName];
if (!engine) throw new Error("Unsupported browser engine: " + browserName);

const deviceProfiles = {
  iphone: devices["iPhone 13"],
  ipad: devices["iPad (gen 7)"],
  android: devices["Pixel 7"]
};
if (deviceName !== "desktop" && !deviceProfiles[deviceName]) {
  throw new Error("Unsupported device profile: " + deviceName);
}

function waitForServer(child, attempts) {
  return new Promise((resolve, reject) => {
    let remaining = attempts;
    const check = () => {
      const req = http.get("http://127.0.0.1:8765/", (res) => {
        res.resume();
        if (res.statusCode === 200) resolve();
        else retry();
      });
      req.on("error", retry);
    };
    const retry = () => {
      if (child.exitCode !== null) return reject(new Error("Python server exited early"));
      remaining -= 1;
      if (remaining <= 0) return reject(new Error("Local app did not start"));
      setTimeout(check, 400);
    };
    check();
  });
}

(async () => {
  const server = spawn("python", ["app.py"], { stdio: "ignore" });
  let browser;
  let context;
  try {
    await waitForServer(server, 30);
    browser = await engine.launch({ headless: true });
    const isMobile = deviceName !== "desktop";
    const contextOptions = isMobile
      ? Object.assign({}, deviceProfiles[deviceName], { isMobile: true, hasTouch: true })
      : { viewport: { width: 320, height: 720 } };
    context = await browser.newContext(contextOptions);
    const page = await context.newPage();
    const unexpectedRequests = [];
    page.on("request", request => {
      if (!request.url().startsWith("http://127.0.0.1:8765/")) {
        unexpectedRequests.push(request.url());
      }
    });
    if (forceXHR) {
      await page.addInitScript(() => { window.fetch = undefined; });
    }
    await page.goto("http://127.0.0.1:8765/", { waitUntil: "load" });
    if (await page.title() !== "Pavlodar Learn AI") throw new Error("Page title mismatch");
    await page.locator("#task").fill("25 + 17");
    await page.locator("#answer").fill("42");
    if (isMobile) await page.locator("#check").tap();
    else await page.locator("#check").click();
    await page.locator("#result.correct").waitFor({ timeout: 5000 });
    if (!(await page.locator("#result").innerText()).includes("Верно")) {
      throw new Error("Correct-answer feedback missing");
    }
    await page.locator("#language").selectOption("kk");
    if (!(await page.locator("#subtitle").innerText()).includes("Интернетсіз")) {
      throw new Error("Kazakh language switch failed");
    }
    await page.locator("#task").fill("2 + 2");
    await page.locator("#answer").fill("5");
    if (isMobile) await page.locator("#check").tap();
    else await page.locator("#check").click();
    await page.locator("#result.incorrect").waitFor({ timeout: 5000 });
    if ((await page.locator("#result").innerText()).includes("4")) {
      throw new Error("Incorrect-answer response reveals solution");
    }
    if (unexpectedRequests.length) {
      throw new Error("Unexpected external requests: " + unexpectedRequests.join(", "));
    }
    const metrics = await page.evaluate(() => ({
      width: window.innerWidth,
      scrollWidth: document.documentElement.scrollWidth,
      touch: "ontouchstart" in window
    }));
    if (metrics.scrollWidth > metrics.width) {
      throw new Error("Horizontal overflow at viewport width " + metrics.width);
    }
    if (isMobile && !metrics.touch) throw new Error("Touch input is not enabled in mobile profile");
    console.log("PASS browser=" + browserName + " device=" + deviceName + " transport=" + (forceXHR ? "XHR" : "native") + " viewport=" + metrics.width);
  } finally {
    if (context) await context.close();
    if (browser) await browser.close();
    server.kill();
  }
})().catch(error => {
  console.error(error);
  process.exit(1);
});
