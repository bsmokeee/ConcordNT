// SPDX-License-Identifier: MIT
const assert = require("node:assert/strict");
const { chromium } = require("playwright");
const path = require("node:path");
const { pathToFileURL } = require("node:url");

const url = pathToFileURL(path.join(__dirname, "index.html")).href;
async function run() {
  const browser = await chromium.launch({
    executablePath: process.env.D18_BROWSER,
    chromiumSandbox: true,
    headless: true,
    args: ["--disable-background-networking", "--disable-sync", "--no-first-run"]
  });
  try {
    console.log("Chromium", browser.version());
    for (const [width, height] of [[1280,720], [1920,1080]]) {
      for (const scale of [1, 1.5]) {
        const context = await browser.newContext({
          viewport: {width: Math.floor(width / scale), height: Math.floor(height / scale)},
          deviceScaleFactor: scale, locale: "en-US", offline: true, serviceWorkers: "block"
        });
        const errors = [];
        await context.route("**/*", route => {
          const address = route.request().url();
          if (address.startsWith(url.slice(0, url.lastIndexOf("/") + 1))) return route.continue();
          errors.push(address);
          return route.abort();
        });
        const page = await context.newPage();
        page.setDefaultTimeout(3200);
        page.on("pageerror", e => errors.push(e.message));
        page.on("console", msg => { if (msg.type() === "error") errors.push(msg.text()); });
        await page.goto(url);
        await journey(page, width, height, scale);
        assert.deepEqual(errors, []);
        console.log(width, height, scale, "PASS");
        await context.close();
      }
    }
  } finally {
    await browser.close();
  }
}
run().catch(err => { console.error(err); process.exitCode = 1; });

async function journey(page, width, height, scale) {
  const q = selector => page.locator(selector);
  const key = code => page.keyboard.press(code);
  const click = selector => q(selector).click();
  const focused = selector => q(selector).evaluate(el => document.activeElement === el);
  const note = q("#document");
  const state = () => note.evaluate(el => ({
    text: el.value, start: el.selectionStart, end: el.selectionEnd,
    direction: el.selectionDirection, focused: document.activeElement === el
  }));
  async function fits(selector) {
    const failures = await page.locator(selector).evaluateAll(els => els.filter(el => {
      const box = el.getBoundingClientRect();
      return box.width && (box.x < -1 || box.y < -1 || box.right > innerWidth + 1 ||
        box.bottom > innerHeight + 1 || el.scrollWidth > el.clientWidth + 1);
    }).map(el => el.id || el.textContent.slice(0, 40)));
    assert.deepEqual(failures, [], selector + " overflow " + JSON.stringify(failures));
  }
  async function search(text) {
    await key("Control+Space");
    assert.ok(await focused("#search"));
    await page.keyboard.type(text);
    await key("Enter");
  }
  const bar = await q("#pinned").boundingBox();
  assert.ok(Math.abs(bar.x + bar.width/2 - Math.floor(width/scale)/2) < 1);
  assert.equal(bar.y + bar.height <= Math.floor(height/scale), true);
  await fits("#editor, #shortcuts button, footer button, .status");
  assert.ok(await focused("#document"));
  await key("Control+End");
  await page.keyboard.type(" Pack a compass.");
  await note.evaluate(el => el.setSelectionRange(5, 13, "backward"));
  const before = await state();
  assert.deepEqual([before.start,before.end,before.direction,before.focused], [5,13,"backward",true]);
  assert.ok(before.text.endsWith(" Pack a compass."));
  await key("Control+Space");
  assert.ok(await focused("#search"));
  await fits("#overlay, #results button, #account, #power");
  await key("Shift+Tab");
  assert.ok(await focused("#power"));
  await key("Enter");
  assert.equal(await q("dialog h2").textContent(), "Power");
  await key("Escape");
  assert.ok(await focused("#power"));
  await key("Tab");
  assert.ok(await focused("#search"));
  await page.keyboard.type("unknown");
  await key("Enter");
  assert.ok(await focused("#search"));
  await q("#search").fill("Summit Run");
  await key("Enter");
  assert.ok(await focused("#advance"));
  assert.match(await q("#progress").textContent(), /Checkpoint 0/);
  await key("Enter");
  assert.ok(await q("#banner").isVisible());
  await key("F6");
  assert.ok(await focused('#overlay [data-open=editor]'));
  await key("Enter");
  assert.deepEqual(await state(), before);
  await page.keyboard.type("Lake");
  const edited = await state();
  assert.equal(edited.text, before.text.slice(0,5) + "Lake" + before.text.slice(13));
  assert.equal(edited.start, 9);

  await search("Notifications");
  assert.ok(await focused("#quiet"));
  await key("Space");
  assert.equal(await q("#quiet").getAttribute("aria-pressed"), "true");
  assert.ok(await q("#banner").isHidden());
  await key("Escape");
  assert.deepEqual(await state(), edited);
  await search("Sound");
  assert.ok(await focused("#output"));
  await key("ArrowDown");
  await key("Tab");
  await key("ArrowRight");
  await key("Escape");
  assert.deepEqual(await state(), edited);
  await click("#tray [data-tray=sound]");
  assert.equal(await q("#output").evaluate(el => el.selectedIndex), 1);
  assert.equal(await q("#volume").inputValue(), "55");
  await key("Escape");
  await click("[data-task=game]");
  assert.match(await q("#progress").textContent(), /Checkpoint 1/);
  await click("#advance");
  assert.match(await q("#progress").textContent(), /Checkpoint 2/);
  assert.ok(await q("#banner").isHidden());
  await click('#game [aria-label=Minimize]');
  assert.deepEqual(await state(), edited);
  await key("F6");
  assert.ok(await focused('#overlay [data-open=game]'));
  await key("Enter");
  assert.ok(await focused("#advance"));
  assert.match(await q("#progress").textContent(), /Checkpoint 2/);
  await click("#pause");
  assert.ok(await q("#advance").isDisabled());
  await click("#pause");
  assert.ok(await q("#advance").isEnabled());
  await click("#game .close");
  assert.deepEqual(await state(), edited);
  await click("#start");
  await click("#more");
  await click('#overlay [data-open=game]');
  assert.match(await q("#progress").textContent(), /Checkpoint 0/);
  await click("#game .close");
  await click("#start");
  await click("#overlay [data-failure]");
  assert.match(await q("dialog strong").textContent(), /could not be found/);
  await key("Enter");
  assert.ok(await q("#game").isHidden());
  assert.deepEqual(await state(), edited);
  await click("#menus button:first-child");
  await fits("#overlay, #overlay button");
  await key("Escape");
  assert.deepEqual(await state(), edited);
  await click("#editor .close");
  await key("Escape");
  assert.deepEqual(await state(), edited);
  await click("#editor .zoom");
  assert.ok(await q("#editor").evaluate(el => el.offsetWidth === innerWidth));
  await click("#editor .zoom");
  await click('#editor [aria-label=Minimize]');
  assert.ok(await q("#editor").isHidden());
  await click("[data-task=editor]");
  assert.deepEqual(await state(), edited);
  await click("[data-task=files]");
  await click("#files [data-open=panel]");
  await q("#view").selectOption("Large icons");
  await click("#applets [data-tray=sound]");
  assert.equal(await q("#output").evaluate(el => el.selectedIndex), 1);
  await key("Escape");
  await click("#panel .close");
  await click("#files .explorer [data-open=editor]");
  assert.deepEqual(await state(), edited);
  await key("Control+s");
  assert.equal(await q("#message").textContent(), "Saved in memory");

  await search("Run");
  assert.ok(await focused("#command"));
  assert.ok(await q("#runOK").isDisabled());
  const unknown = 'devmgmt.msc /other <unavailable>';
  await q("#command").fill(unknown);
  await key("Enter");
  assert.match(await q("#overlay strong").textContent(), /unavailable/);
  assert.ok(await q("#manager").isHidden());
  await key("Enter");
  assert.ok(await focused("#command"));
  assert.equal(await q("#command").inputValue(), unknown);
  await click("#browse");
  assert.ok(await focused("#choices"));
  await key("Escape");
  assert.equal(await q("#command").inputValue(), unknown);
  await click("#browse");
  await click("#choose");
  assert.equal(await q("#command").inputValue(), "devmgmt.msc");
  await key("Enter");
  assert.ok(await focused("#adapters"));
  assert.ok(await q("#ethernet").isHidden());
  await key("ArrowRight");
  await key("ArrowDown");
  assert.ok(await focused("#ethernet"));
  await key("Shift+F10");
  assert.equal(await q("#overlay button").textContent(), "Properties");
  await key("Enter");
  assert.ok(await focused("#generalTab"));
  await key("ArrowRight");
  assert.ok(await focused("#driverTab"));
  assert.equal(await q("#driverTab").getAttribute("aria-selected"), "true");
  assert.ok(await q("#generalPage").isHidden());
  assert.equal(await q("#driverPage button:disabled").count(), 2);
  await fits("#overlay, #driverPage, #driverPage button, #pinned, #tray");
  await key("Tab");
  assert.ok(await focused("#driverPage"));
  await key("Tab");
  assert.ok(await focused("#propertiesOK"));
  await key("Tab");
  await key("Tab");
  assert.ok(await focused("#driverTab"));
  await key("Escape");
  assert.ok(await focused("#ethernet"));
  await key("ArrowLeft");
  await key("ArrowLeft");
  assert.equal(await q("#adapters").getAttribute("aria-expanded"), "false");
  await click("#manager .close");
  assert.ok(await q("[data-task=manager]").isHidden());
  assert.deepEqual(await state(), edited);
  await key("Control+Shift+Space");
  assert.equal(await q("#command").inputValue(), "devmgmt.msc");
  await click("#runCancel");
  assert.deepEqual(await state(), edited);
  await search("devmgmt.msc");
  assert.ok(await focused("#adapters"));
  await click("#adapters > span");
  await q("#ethernet").click({button:"right"});
  await click("#overlay button");
  await click("#driverTab");
  assert.ok(await q("#driverPage").isVisible());
  await click("#propertiesCancel");
  assert.ok(await focused("#ethernet"));
  await click("#manager .close");
  assert.deepEqual(await state(), edited);
  await key("Control+Shift+Space");
  await q("#command").fill('"Summit Run"');
  await key("Enter");
  assert.ok(await focused("#advance"));
  await click("#game .close");
  assert.deepEqual(await state(), edited);

  await page.emulateMedia({ forcedColors:"active", reducedMotion:"reduce" });
  await page.goto(url + "?labels=de");
  assert.ok(await page.evaluate(() => matchMedia("(forced-colors: active)").matches &&
    matchMedia("(prefers-reduced-motion: reduce)").matches));
  assert.ok(!(await state()).text.includes("compass"));
  await key("Control+Space");
  await fits("#overlay, #results button");
  await key("Escape");
  await click("#tray [data-tray=alerts]");
  await fits("#overlay, #quiet");
  await click("#quiet");
  await key("Escape");
  await click("#tray [data-tray=sound]");
  await key("ArrowDown");
  assert.match(await q("#device").textContent(), /Kopfhörer/);
  await fits("#overlay, #device, #output");
  await key("Escape");
  assert.ok(await focused("#document"));
  await search("Device Manager");
  assert.ok(await focused("#adapters"));
  await key("ArrowRight");
  await key("ArrowRight");
  await key("Enter");
  await key("End");
  assert.ok(await focused("#driverTab"));
  await fits("#overlay, #driverPage, #propertiesCancel");
  await key("Escape");
  assert.ok(await focused("#ethernet"));
}
