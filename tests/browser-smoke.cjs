const { spawn } = require("child_process");
const http = require("http");
const { chromium, firefox, webkit } = require("playwright");

const browserName = process.argv[2] || "chromium";
const forceXHR = process.argv[3] === "xhr";
const engines = { chromium, firefox, webkit };
const engine = engines[browserName];
if (!engine) throw new Error("Unsupported browser engine: " + browserName);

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
  try {
    await waitForServer(server, 30);
    browser = await engine.launch({ headless: true });
    const page = await browser.newPage({ viewport: { width: 320, height: 720 } });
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
    await page.locator("#check").click();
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
    await page.locator("#check").click();
    await page.locator("#result.incorrect").waitFor({ timeout: 5000 });
    if ((await page.locator("#result").innerText()).includes("4")) {
      throw new Error("Incorrect-answer response reveals solution");
    }
    if (unexpectedRequests.length) {
      throw new Error("Unexpected external requests: " + unexpectedRequests.join(", "));
    }
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    if (overflow) throw new Error("Horizontal overflow at 320px viewport");
    console.log("PASS " + browserName + " transport=" + (forceXHR ? "XHR" : "native"));
  } finally {
    if (browser) await browser.close();
    server.kill();
  }
})().catch(error => {
  console.error(error);
  process.exit(1);
});
