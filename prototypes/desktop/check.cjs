// SPDX-License-Identifier: MIT
const assert = require("node:assert/strict");
const { chromium } = require("playwright");
const path = require("node:path");
const { readFileSync, realpathSync } = require("node:fs");
const { createHash } = require("node:crypto");
const { pathToFileURL } = require("node:url");

const url = pathToFileURL(path.join(__dirname, "index.html")).href;
const emblem = path.resolve(__dirname, "../../assets/branding/concordnt-gold-icon.png");
const emblemURL = pathToFileURL(emblem).href;
assert.equal(realpathSync(emblem), emblem);
assert.equal(createHash("sha256").update(readFileSync(emblem)).digest("hex"),
  "db17b7c7704a476dd56ca77f46636e1c28e49dd27ea0f305a009495d62173bc0");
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
          if (address === emblemURL && route.request().resourceType() === "image") return route.continue();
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
  // Geometry only. The study has no access to a reference desktop or its settings.
  const sheet = {};
  async function measure(name, selector) {
    const rect = await q(selector).boundingBox();
    assert.ok(rect && rect.width && rect.height, name + " must be visible");
    const {x, y, width:w, height:h} = rect;
    sheet[name] = [x, y, w, h].map(Math.round).join(",");
    return rect;
  }
  async function checkStart(keyName) {
    const start = page.getByRole("button", {name:"Start", exact:true});
    assert.equal(await start.getAttribute("id"), "start");
    const image = start.locator("img");
    assert.deepEqual(await image.evaluate(async node => {
      await node.decode();
      return [node.currentSrc, node.alt, node.naturalWidth, node.naturalHeight];
    }), [emblemURL, "", 1254, 1254]);
    const tile = await image.boundingBox(), hit = await start.boundingBox();
    assert.ok(tile && hit && tile.width === 32 && tile.height === 32);
    assert.ok(hit.width >= tile.width && hit.height >= tile.height);
    for (const [axis, extent] of [["x","width"], ["y","height"]]) {
      assert.ok(Math.abs(tile[axis] + tile[extent]/2 - hit[axis] - hit[extent]/2) < 1);
    }
    await q("#guide").focus();
    await key("Tab");
    assert.ok(await focused("#start"));
    assert.ok(await start.evaluate(el => el.matches(":focus-visible") &&
      getComputedStyle(el).outlineStyle !== "none"));
    await key(keyName);
    assert.ok(await focused("#search"));
    await key("Escape");
    assert.ok(await focused("#document"));
  }
  async function checkBar(name, expected) {
    const group = await measure(name, "#pinned");
    const guide = await q("#guide").boundingBox();
    const tray = await q("#tray").boundingBox();
    const viewport = page.viewportSize();
    assert.equal(await q("#pinned button:visible").count(), expected);
    assert.ok(Math.abs(group.x + group.width/2 - viewport.width/2) < 1, name + " off center");
    assert.ok(guide.x + guide.width <= group.x && group.x + group.width <= tray.x,
      name + " overlaps a side control");
    assert.ok(group.y + group.height <= viewport.height);
  }
  await measure("Taskbar", "footer");
  await checkBar("Center group", 7);
  await measure("Normal editor", "#editor");
  await fits("#editor, #shortcuts button, footer button, .status");
  assert.ok(await focused("#document"));
  await checkStart("Enter");
  await key("Control+End");
  await page.keyboard.type(" Pack a compass.");
  await note.evaluate(el => el.setSelectionRange(5, 13, "backward"));
  const before = await state();
  assert.deepEqual([before.start,before.end,before.direction,before.focused], [5,13,"backward",true]);
  assert.ok(before.text.endsWith(" Pack a compass."));
  await key("Control+Space");
  assert.ok(await focused("#search"));
  await fits("#overlay, #results button, #account, #power");
  await measure("Start", "dialog.start");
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
  await measure("File menu", "dialog.popup");
  await fits("#overlay, #overlay button");
  await key("Escape");
  assert.deepEqual(await state(), edited);
  await click("#editor .close");
  await measure("Unsaved dialog", "dialog.box");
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
  await measure("Explorer", "#files");
  await click("#files [data-open=panel]");
  await measure("Control Panel", "#panel");
  await measure("Sound category", "#applets [data-tray=sound]");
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

  // Run and Start share a single fictional adapter. Walk out through every cancel.
  async function expectDetails(ip, dns, metric) {
    await click("#details");
    assert.ok(await focused("#back"));
    assert.deepEqual(await q("#currentIP, #currentDNS, #currentMetric").allTextContents(), [ip, dns, metric]);
    await fits("#overlay, #overlay dl, #overlay dd, #back");
    await key("Escape");
    assert.ok(await focused("#details"));
  }
  async function invalid(selector, value, corrected) {
    await q(selector).fill(value);
    await click("#accept");
    assert.ok(await focused(selector));
    assert.equal(await q(selector).getAttribute("aria-invalid"), "true");
    assert.ok(await q("#networkError").textContent());
    await fits("#overlay, #networkError, #accept, #back");
    await q(selector).fill(corrected);
    assert.equal(await q("#networkError").textContent(), "");
  }
  const defaults = ["192.0.2.42","192.0.2.53","Automatic"];
  await key("Control+Shift+Space");
  await q("#command").fill("ncpa.cpl");
  await key("Enter");
  assert.ok(await focused("#ethernetLink"));
  await key("Shift+F10");
  assert.ok(await focused("#statusMenu"));
  await key("Enter");
  await expectDetails(...defaults);
  await click("#properties");
  assert.ok(await focused("#bindings"));
  await key("Enter");
  assert.ok(await focused("#autoIP"));
  assert.ok(await q("#ip").isDisabled() && await q("#preferred").isDisabled());
  await key("ArrowDown");
  assert.ok(await focused("#autoIPManual"));
  await key("Shift+Tab");
  assert.ok(await focused("#back"));
  await key("Tab");
  assert.ok(await focused("#autoIPManual"));
  await click("#autoDNSManual");
  await invalid("#ip","192.0.2.300","192.0.2.91");
  await invalid("#mask","255.0.255.0","255.255.255.0");
  await invalid("#mask","255.255.255.254","255.255.254.0");
  await invalid("#gateway","192.0.4.8","192.0.3.1");
  await invalid("#alternate","192.0.2.53","192.0.2.54");
  await click("#advanced");
  assert.ok(await focused("#autoMetric") && await q("#metric").isDisabled());
  await key("Space");
  await invalid("#metric","0","77");
  await key("Escape");
  assert.ok(await focused("#advanced"));
  assert.equal(await q("#ip").inputValue(), "192.0.2.91");
  await click("#advanced");
  assert.ok(await q("#autoMetric").isChecked());
  await click("#autoMetric");
  await q("#metric").fill("77");
  await click("#accept");
  assert.ok(await focused("#advanced"));
  await click("#back");
  assert.ok(await focused("#bindings"));
  await click("#ipv4");
  assert.ok(await q("#autoIP").isChecked() && await q("#autoDNS").isChecked());
  await click("#advanced");
  assert.ok(await q("#autoMetric").isChecked());
  await key("Escape");
  await click("#autoIPManual");
  await q("#ip").fill("192.0.2.77");
  await click("#accept");
  assert.ok(await focused("#bindings"));
  await click("#back");
  assert.ok(await focused("#properties"));
  await expectDetails(...defaults);
  await click("#back");
  assert.ok(await focused("#ethernetLink"));
  await click("#network .close");
  assert.deepEqual(await state(), edited);

  await search("Network Connections");
  assert.ok(await focused("#ethernetLink"));
  await q("#ethernetLink").click({button:"right"});
  await click("#propertiesMenu");
  await click("#ipv4");
  await click("#autoIPManual");
  await q("#ip").fill("192.0.2.91");
  await q("#mask").fill("255.255.254.0");
  await q("#gateway").fill("192.0.3.1");
  await click("#autoDNSManual");
  await q("#preferred").fill("192.0.2.54");
  await click("#advanced");
  await click("#autoMetric");
  await q("#metric").fill("77");
  await click("#accept");
  await click("#accept");
  await click("#accept");
  assert.ok(await focused("#ethernetLink"));
  await key("Enter");
  await expectDetails("192.0.2.91","192.0.2.54","77");
  await key("Escape");
  await click("#linkProperties");
  await click("#ipv4");
  assert.ok(await focused("#autoIPManual"));
  await click("#autoIP");
  await click("#autoDNS");
  await click("#advanced");
  assert.equal(await q("#metric").inputValue(), "77");
  await click("#autoMetric");
  await click("#accept");
  await click("#accept");
  await click("#accept");
  assert.ok(await focused("#linkProperties"));
  await click("#linkStatus");
  await expectDetails(...defaults);
  await key("Escape");
  assert.ok(await focused("#linkStatus"));
  await click("#network .close");
  assert.deepEqual(await state(), edited);

  // The registry study uses only a local key tree and its own path copy slot.
  const root = "Computer\\HKEY_CURRENT_USER";
  const testPath = root + "\\Software\\ConcordStudy";
  const treeFocus = "#regTree [aria-selected=true]";
  const valueFocus = "#regValues [aria-selected=true]";
  await key("Control+Shift+Space");
  await q("#command").fill("regedit");
  await key("Enter");
  assert.ok(await focused(treeFocus));
  assert.equal(await q("#regAddress").inputValue(), root);
  assert.ok(await q("#regRecall").isDisabled() && await q("#regModify").isDisabled());
  for (let i = 0; i < 4; i++) await key("ArrowRight");
  assert.equal(await q("#regAddress").inputValue(), testPath);
  assert.deepEqual(await q("#regValues span").allTextContents(),
    ["Greeting","REG_SZ","Trail map","LastView","REG_SZ","Trail notes"]);
  await click("#regCopy");
  assert.equal(await q("#regMessage").textContent(), "Page copy · " + testPath);
  await fits("#registry, #regTree, #regValues, #regAddress, #regMessage, #pinned, #tray");
  await key("Tab");
  assert.ok(await focused(treeFocus));
  await key("ArrowLeft");
  assert.equal(await q("#regAddress").inputValue(), root + "\\Software");
  await key("ArrowLeft");
  assert.equal(await q(treeFocus).getAttribute("aria-expanded"), "false");
  await click("#regRecall");
  assert.equal(await q("#regAddress").inputValue(), testPath);
  assert.ok(await focused(treeFocus));
  await key("ArrowDown");
  assert.equal(await q("#overlay").getAttribute("aria-label"), "Access denied");
  await key("Escape");
  assert.ok(await focused(treeFocus));
  assert.equal(await q("#regAddress").inputValue(), testPath);
  await key("Tab");
  assert.ok(await focused(valueFocus));
  await key("ArrowDown");
  await key("Enter");
  assert.ok(await focused("#regData"));
  assert.equal(await q("#regName").inputValue(), "LastView");
  await q("#regData").fill("Discard this");
  await key("Escape");
  assert.ok(await focused(valueFocus));
  assert.equal(await q(valueFocus + " span:last-child").textContent(), "Trail notes");
  await key("Control+f");
  assert.ok(await focused("#regQuery"));
  assert.ok(await q("#regOK").isDisabled());
  await q("#regQuery").fill("tRAil");
  await key("Enter");
  assert.equal(await q(valueFocus + " span:first-child").textContent(), "Greeting");
  await key("F3");
  assert.equal(await q(valueFocus + " span:first-child").textContent(), "LastView");
  await key("F3");
  assert.match(await q("#overlay article").textContent(), /Finished searching/);
  await click("#regBack");
  assert.ok(await focused(valueFocus));
  await q(valueFocus).dblclick();
  const literal = '<span id="untrusted">Fixture</span>';
  await q("#regData").fill(literal);
  await key("Enter");
  assert.equal(await q(valueFocus + " span:last-child").textContent(), literal);
  assert.equal(await q("#untrusted").count(), 0);
  assert.ok(await focused(valueFocus));
  await click("#registry .close");
  assert.deepEqual(await state(), edited);

  await search("Registry Editor");
  assert.ok(await focused(treeFocus));
  assert.equal(await q("#regAddress").inputValue(), root);
  await q("#regAddress").fill(root + "\\Unknown");
  await key("Enter");
  await key("Escape");
  assert.ok(await focused("#regAddress"));
  assert.equal(await q("#regAddress").inputValue(), root + "\\Unknown");
  await q("#regAddress").fill(testPath);
  await key("Enter");
  assert.ok(await focused(treeFocus));
  await click("#regFind");
  await q("#regQuery").fill("LastView");
  await click("#regOK");
  await click("#regModify");
  assert.equal(await q("#regData").inputValue(), literal);
  await click("#regBack");
  assert.ok(await focused(valueFocus));
  await click("#registry .close");
  assert.deepEqual(await state(), edited);

  await page.emulateMedia({ forcedColors:"active", reducedMotion:"reduce" });
  await page.goto(url + "?labels=de");
  await checkStart("Space");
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
  await search("ncpa.cpl");
  assert.ok(await focused("#ethernetLink"));
  await fits("#network, #ethernetLink, #pinned, #tray");
  await key("Enter");
  await click("#properties");
  await click("#ipv4");
  await fits("#overlay, #overlay fieldset, #advanced, #back");
  await click("#advanced");
  await fits("#overlay, #metric, #accept");
  for (const selector of ["#advanced","#bindings","#properties","#ethernetLink"]) {
    await key("Escape");
    assert.ok(await focused(selector));
  }
  await search("regedit");
  assert.ok(await focused(treeFocus));
  await checkBar("Three utilities (forced colors)", 10);
  await click("#regTree button:first-child span");
  await q("#regTree button").nth(1).dblclick();
  await q("#regTree button").nth(2).click();
  assert.equal(await q("#regAddress").inputValue(), testPath);
  assert.equal(await q("#regValues button:last-child span:last-child").textContent(), "Trail notes");
  await fits("#registry, #regTree, #regValues, #regAddress, #pinned, #tray");
  await click("#regModify");
  await fits("#overlay, #regData, #regBack");
  await key("Escape");
  assert.ok(await focused(valueFocus));
  if (process.argv.includes("--measure")) {
    const screen = width + "×" + height + " at " + scale*100 + "%";
    console.log("| " + [screen, ...Object.values(sheet)].join(" | ") + " |");
  }
}
