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

const BASE = "http://127.0.0.1:8765";

function waitForServer(child, attempts) {
  return new Promise((resolve, reject) => {
    let remaining = attempts;
    const check = () => {
      const req = http.get(BASE + "/health", (res) => {
        res.resume();
        if (res.statusCode === 200) resolve();
        else retry();
      });
      req.on("error", retry);
    };
    const retry = () => {
      if (child.exitCode !== null) return reject(new Error("Python API server exited early"));
      remaining -= 1;
      if (remaining <= 0) return reject(new Error("Local API did not start"));
      setTimeout(check, 500);
    };
    check();
  });
}

(async () => {
  const server = spawn("python", [
    "-m", "uvicorn", "app.server:app", "--host", "127.0.0.1", "--port", "8765"
  ], { stdio: "ignore" });
  let browser;
  let context;
  try {
    await waitForServer(server, 40);
    browser = await engine.launch({ headless: true });
    const isMobile = deviceName !== "desktop";
    const contextOptions = isMobile
      ? Object.assign({}, deviceProfiles[deviceName], { isMobile: true, hasTouch: true })
      : { viewport: { width: 320, height: 720 } };
    context = await browser.newContext(contextOptions);
    const page = await context.newPage();
    const unexpectedRequests = [];
    page.on("request", request => {
      if (!request.url().startsWith(BASE + "/")) unexpectedRequests.push(request.url());
    });
    if (forceXHR) {
      await page.addInitScript(() => { window.fetch = undefined; });
    }

    await page.goto(BASE + "/", { waitUntil: "load" });
    if (await page.title() !== "Pavlodar Learn AI") throw new Error("Page title mismatch");

    const brandLogo = page.locator(".brand img");
    await brandLogo.waitFor({ state: "visible" });
    const logoLoaded = await brandLogo.evaluate(img => img.complete && img.naturalWidth > 0);
    if (!logoLoaded) throw new Error("Brand SVG logo did not load");

    // Use XHR for this harness check so the fallback path itself never depends on fetch().
    const appManifest = await page.evaluate(() => new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open("GET", "/manifest.webmanifest");
      xhr.onload = () => {
        if (xhr.status < 200 || xhr.status >= 300) return reject(new Error("App manifest did not load"));
        try {
          const manifest = JSON.parse(xhr.responseText);
          const icon = manifest.icons && manifest.icons[0];
          if (!icon || !icon.src) return reject(new Error("App icon is missing from manifest"));
          const iconXhr = new XMLHttpRequest();
          iconXhr.open("GET", icon.src);
          iconXhr.onload = () => resolve(iconXhr.status >= 200 && iconXhr.status < 300);
          iconXhr.onerror = () => reject(new Error("App SVG icon request failed"));
          iconXhr.send();
        } catch (error) { reject(error); }
      };
      xhr.onerror = () => reject(new Error("App manifest request failed"));
      xhr.send();
    }));
    if (!appManifest) throw new Error("App SVG icon did not load");

    const taskPicker = page.locator("#taskPicker");
    await page.waitForFunction(() => {
      const picker = document.querySelector("#taskPicker");
      return picker && picker.options.length > 1;
    }, { timeout: 10000 });
    const taskId = await taskPicker.locator("option").nth(1).getAttribute("value");
    if (!taskId) throw new Error("No selectable task was loaded");
    await taskPicker.selectOption(taskId);
    if (!(await page.locator("#task").inputValue())) throw new Error("Selected task text is empty");

    await page.locator("#answer").fill("definitely-not-the-reference-answer");
    if (isMobile) await page.locator("#check").tap();
    else await page.locator("#check").click();
    await page.locator("#result.response").waitFor({ timeout: 15000 });
    if (!(await page.locator("#result").innerText()).trim()) {
      throw new Error("Tutor response is empty");
    }

    const publicTasks = await page.evaluate(() => new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open("GET", "/api/tasks?subject=physics&language=ru");
      xhr.onload = () => {
        if (xhr.status < 200 || xhr.status >= 300) return reject(new Error("Task catalog request failed"));
        try { resolve(JSON.parse(xhr.responseText)); }
        catch (error) { reject(error); }
      };
      xhr.onerror = () => reject(new Error("Task catalog network error"));
      xhr.send();
    }));
    if (!publicTasks.length || Object.prototype.hasOwnProperty.call(publicTasks[0], "correct_answer")) {
      throw new Error("Public task catalog is empty or exposes the reference answer");
    }

    await page.locator("#language").selectOption("kk");
    await page.waitForFunction(() => document.querySelector("#subtitle").innerText.includes("Интернетсіз"));
    await page.waitForFunction(() => {
      const picker = document.querySelector("#taskPicker");
      return picker && picker.options.length > 1;
    }, { timeout: 10000 });

    if (unexpectedRequests.length) {
      throw new Error("Unexpected external requests: " + unexpectedRequests.join(", "));
    }
    const metrics = await page.evaluate(() => {
      const width = document.documentElement.clientWidth;
      const offenders = Array.from(document.querySelectorAll("body *"))
        .map(element => {
          const rect = element.getBoundingClientRect();
          const style = getComputedStyle(element);
          return {
            tag: element.tagName.toLowerCase(),
            id: element.id || "",
            className: typeof element.className === "string" ? element.className : "",
            right: Math.round(rect.right),
            left: Math.round(rect.left),
            width: Math.round(rect.width),
            position: style.position
          };
        })
        .filter(item => item.width > 0 && (item.right > width + 1 || item.left < -1))
        .sort((a, b) => b.right - a.right)
        .slice(0, 8);
      return {
        width,
        scrollWidth: document.documentElement.scrollWidth,
        touch: "ontouchstart" in window,
        offenders
      };
    });
    if (metrics.scrollWidth > metrics.width) {
      throw new Error("Horizontal overflow at viewport width " + metrics.width +
        "; elements: " + JSON.stringify(metrics.offenders));
    }
    if (isMobile && !metrics.touch) throw new Error("Touch input is not enabled in mobile profile");
    console.log("PASS browser=" + browserName + " device=" + deviceName +
      " transport=" + (forceXHR ? "XHR" : "native") + " viewport=" + metrics.width);
  } finally {
    if (context) await context.close();
    if (browser) await browser.close();
    server.kill();
  }
})().catch(error => {
  console.error(error);
  process.exit(1);
});
