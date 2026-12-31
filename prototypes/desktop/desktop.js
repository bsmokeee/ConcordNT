// SPDX-License-Identifier: MIT
"use strict";

// Fictional state only. No network, persistence, native APIs or OS shortcuts.
const byId = id => document.getElementById(id);
const overlay = byId("overlay");
const note = byId("document");
const apps = {
  manager: { name: "Device Manager", title: "Device Manager", target: "#manager [tabindex='0']", command:"devmgmt.msc" },
  network: { name: "Network Connections", title: "Network Connections", target:"#ethernetLink", command:"ncpa.cpl" },
  registry: { name: "Registry Editor", title: "Registry Editor", target:"#regTree [tabindex='0']", command:"regedit" },
  files:  { name: "Concord Explorer", title: "Documents", target: "#files .explorer button" },
  editor: { name: "Notepad", title: "Trail notes.txt", target: "#document" },
  game:   { name: "Summit Run", title: "Summit Run", target: "#advance" },
  panel:  { name: "Control Panel", title: "Control Panel", target: "#view" },
};
const names = Object.keys(apps);
const pinned = names.filter(id => !apps[id].command);
const utilities = names.filter(id => apps[id].command);
const stack = [];
let active, saved = note.value, paused = false, stage = 0;
let overlayBack = null, bannerTimer;
let selection = [0, 0, "forward"], quiet = false, dismissed = false;
let volume = 54, output = 0, wordWrap = true, allApps = false;
const long = location.search === "?labels=de";
const outputs = long
  ? ["Lautsprecher (integriertes Audiogerät)", "Kopfhörer (USB-Audiogerät mit Mikrofon)"]
  : ["Speakers (Built-in Audio)", "Headphones (USB Audio)"];

const icon = name => `<svg aria-hidden="true"><use href="#i-${name}"/></svg>`;
const task = (name, label, attr) =>
  `<button title="${label}" aria-label="${label}" ${attr}>${icon(name)}</button>`;
byId("pinned").innerHTML = task("start", "Start", 'id="start"') +
  task("search", "Search", 'id="find" data-alt') + task("switch", "Switch windows", 'id="switch"') +
  [...pinned, ...utilities].map(id => task(id, apps[id].name, `data-task="${id}"`)).join("");
byId("shortcuts").innerHTML = ["files", "panel", "editor", "game"].map(id =>
  `<button data-open="${id}">${icon(id)}${id === "editor" ? apps[id].title : apps[id].name}</button>`
).join("");

function status() {
  const before = note.value.slice(0, note.selectionDirection === "backward" ? note.selectionStart : note.selectionEnd);
  const lines = before.split("\n");
  byId("caret").textContent = `Ln ${lines.length}, Col ${lines.at(-1).length + 1}`;
  byId("editor").querySelector(".title span").textContent =
    (note.value === saved ? "" : "*") + "Trail notes.txt - Notepad";
}
note.onblur = () => { selection = [note.selectionStart, note.selectionEnd, note.selectionDirection]; };
note.oninput = () => { byId("message").textContent = ""; status(); };
note.onselect = note.onkeyup = note.onclick = status;

function focusApp() {
  if (!active) return byId("start").focus();
  if (active === "editor") {
    note.focus({preventScroll:true});
    note.setSelectionRange(...selection);
    status();
  } else {
    const target = active === "game" && paused ? byId("pause") : document.querySelector(apps[active].target);
    target.focus();
  }
}
function updateWindows() {
  for (const id of names) {
    const taskButton = document.querySelector(`[data-task="${id}"]`);
    taskButton.hidden = !pinned.includes(id) && !stack.includes(id);
    taskButton.classList.toggle("open", stack.includes(id));
    taskButton.setAttribute("aria-pressed", String(id === active));
    byId(id).classList.toggle("active", id === active);
    byId(id).style.zIndex = stack.indexOf(id) + 1;
  }
}
function activate(id, focus = true) {
  if (overlay.open) overlay.close();
  overlayBack = null;
  if (stack.includes(id)) stack.splice(stack.indexOf(id), 1);
  stack.push(id);
  active = id;
  byId(id).hidden = false;
  updateWindows();
  if (focus) focusApp();
}
function hide(id, close) {
  if (close) {
    stack.splice(stack.indexOf(id), 1);
    if (id === "manager") resetTree();
    if (id === "game") {
      paused = false;
      stage = 0;
      gameState();
    }
  }
  byId(id).hidden = true;
  active = stack.findLast(name => !byId(name).hidden);
  updateWindows();
  focusApp();
}
function zoom(id) {
  const full = byId(id).classList.toggle("zoomed");
  const toggle = byId(id).querySelector(".zoom");
  toggle.setAttribute("aria-label", full ? "Restore" : "Maximize");
  toggle.textContent = full ? "❐" : "□";
}
for (const id of names) {
  const win = byId(id);
  win.insertAdjacentHTML("afterbegin", `<header class="title">${icon(id)}<span>${apps[id].title}</span>
    <button aria-label="Minimize">─</button><button class="zoom" aria-label="Maximize">□</button>
    <button class="close" aria-label="Close">×</button></header>`);
  win.addEventListener("pointerdown", () => { if (active !== id) activate(id, false); });
  win.addEventListener("focusin", () => { if (active !== id) activate(id, false); });
  win.querySelector(".title span").ondblclick = () => zoom(id);
  win.querySelector(".title button").onclick = () => hide(id, false);
  win.querySelector(".zoom").onclick = () => zoom(id);
  win.querySelector(".close").onclick = () => {
    if (id === "editor" && saved !== note.value) {
      box("Notepad", "Save changes to Trail notes.txt?", "This simulation keeps saved text only until you reload.",
        [["Save", () => { save(); hide(id, true); }],
         ["Don't Save", () => { note.value = saved; selection = [0,0,"forward"]; status(); hide(id, true); }],
         ["Cancel", focusApp]]);
    } else hide(id, true);
  };
}

// All markup below comes from fixed fixture strings. Typed text stays in form controls.
function show(kind, name, html, target = "button") {
  overlay.className = kind;
  overlay.setAttribute("aria-label", name);
  overlay.innerHTML = html;
  if (!overlay.open) overlay.showModal();
  overlay.scrollTop = 0;
  overlay.querySelector(target)?.focus();
}
function dismiss() {
  if (overlayBack) {
    const back = overlayBack;
    overlayBack = null;
    return back();
  }
  overlay.close();
  focusApp();
}
overlay.oncancel = event => { event.preventDefault(); dismiss(); };
overlay.addEventListener("click", event => {
  if (event.target !== overlay || overlay.classList.contains("box")) return;
  const r = overlay.getBoundingClientRect();
  if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dismiss();
});
overlay.addEventListener("keydown", event => {
  if (event.key !== "Tab") return;
  const stops = [...overlay.querySelectorAll("input, select, button:not(:disabled), [tabindex]")]
    .filter(el => el.tabIndex >= 0 && !el.disabled &&
      (el.type !== "radio" || el.checked) && el.getClientRects().length);
  const first = stops[0], last = stops[stops.length - 1];
  if (document.activeElement === (event.shiftKey ? first : last)) {
    event.preventDefault();
    (event.shiftKey ? last : first).focus();
  }
});
function box(title, heading, detail, actions = [["OK", focusApp]]) {
  show("box", title, `<h2>${title}</h2><article><strong>${heading}</strong><p>${detail}</p></article>
    <div class="actions">${actions.map(([label]) => `<button class="action">${label}</button>`).join("")}</div>`);
  overlay.querySelectorAll("button").forEach((button, i) => {
    button.onclick = () => { overlay.close(); actions[i][1](); };
  });
}
function failedLaunch() {
  box("Summit Run", "The game folder could not be found.",
    "This shortcut points to a disconnected drive. Your work is unchanged. Return to your app and use the pinned copy in Start.",
    [["Return to app", focusApp]]);
}
function start() {
  overlayBack = null;
  allApps = false;
  show("start", "Start", `<label class="search">${icon("search")}
    <input id="search" aria-label="Search apps" placeholder="Search for apps and documents" autocomplete="off"></label>
    <div id="results"></div>
    <div class="account"><button id="account"><span class="avatar">A</span>Alex</button>
    <button id="power" aria-label="Power">${icon("power")}</button></div>`, "input");
  const search = byId("search");
  function results() {
    const query = search.value.trim().toLowerCase();
    const entries = [
      ...pinned.map(id => ({ id, name:apps[id].name, alias:apps[id].title, image:id })),
      { id:"sound", name:"Sound", image:"sound" }, { id:"alerts", name:"Notifications", image:"bell" }
    ];
    if (query || allApps) {
      for (const id of utilities) entries.push({id, name:apps[id].name, alias:apps[id].command, image:id});
      entries.push({id:"run", name:"Run", image:"run"});
    }
    const matches = entries.filter(item =>
      [item.name, item.alias].join(" ").toLowerCase().includes(query));
    if (allApps) matches.sort((a,b) => a.name.localeCompare(b.name));
    if (query) matches.sort((a,b) => Number(b.name.toLowerCase() === query) - Number(a.name.toLowerCase() === query));
    const heading = query ? "Results" : allApps ? "All apps" : "Pinned";
    byId("results").innerHTML = `<div class="heading"><h2>${heading}</h2>
      <button id="more">${query ? "Clear" : allApps ? "‹ Back" : "All apps　›"}</button></div>
      <div class="${query || allApps ? "list" : "pins"}">${matches.map(item =>
        `<button data-${apps[item.id] ? "open" : "tray"}="${item.id}">${icon(item.image)}${item.name}</button>`
      ).join("") || '<p role="status">No matching apps. Try Notepad or Summit Run.</p>'}</div>`;
    if (!query && !allApps) byId("results").insertAdjacentHTML("beforeend", `
      <div class="heading"><h2>Recommended</h2></div>
      <div class="recents">
        <button data-open="editor">${icon("editor")}<span>Trail notes.txt<small>Documents</small></span></button>
        <button data-failure>${icon("game")}<span>Summit Run<small>Missing shortcut</small></span></button>
      </div>`);
    byId("more").onclick = () => {
      allApps = !query && !allApps;
      search.value = "";
      results();
      search.focus();
    };
  }
  results();
  search.oninput = results;
  search.onkeydown = event => {
    if (event.key === "Enter" && !event.isComposing) {
      event.preventDefault();
      overlay.querySelector("#results [data-open], #results [data-tray]")?.click();
    }
  };
  function unavailable(id, title, detail) {
    const previous = search.value;
    const list = allApps;
    overlayBack = () => {
      start();
      if (list) byId("more").click();
      byId("search").value = previous;
      byId("search").oninput();
      byId(id).focus();
    };
    box(title, title + " controls are unavailable", detail, [["Back", overlayBack]]);
  }
  byId("account").onclick = () => unavailable("account","Account","Alex is a fictional local account. No sign-in data is used.");
  byId("power").onclick = () => unavailable("power","Power","This study cannot shut down, restart or sleep a device.");
}
function switcher() {
  if (!stack.length) return start();
  // Minimized windows stay in the stack even when a lower window becomes active.
  const ordered = stack.filter(id => id !== active).reverse();
  if (active) ordered.push(active);
  show("switcher", "Switch windows", ordered.map(id =>
    `<button data-open="${id}">${icon(id)}${apps[id].title}</button>`).join(""));
}

function save() {
  saved = note.value;
  status();
  byId("message").textContent = "Saved in memory";
}
const menus = {
  File: [["Save", save], ["Exit", () => byId("editor").querySelector(".close").click()]],
  Edit: [["Select All", () => { selection = [0, note.value.length, "forward"]; focusApp(); }]],
  Format: [["Word Wrap", () => { wordWrap = !wordWrap; note.wrap = wordWrap ? "soft" : "off"; }]],
  View: [["Status Bar", () => { const bar = document.querySelector("#editor .status"); bar.hidden = !bar.hidden; }]],
  Help: [["About Notepad", () => box("Notepad", "Trail notes", "Edits and saves stay in this page. Reloading resets all simulated changes.")]],
};
for (const [title, entries] of Object.entries(menus)) {
  const button = document.createElement("button");
  button.textContent = title;
  byId("menus").append(button);
  button.onclick = () => {
    const rect = button.getBoundingClientRect();
    show("popup", title, entries.map(([name]) => `<button>${name}</button>`).join(""));
    overlay.style.setProperty("--left", rect.left + "px");
    overlay.style.setProperty("--top", rect.bottom + "px");
    overlay.querySelectorAll("button").forEach((item,i) => {
      item.onclick = () => { dismiss(); entries[i][1](); };
    });
  };
}

function gameState() {
  byId("progress").textContent = `${paused ? "Paused" : stage === 4 ? "Finish" : "On course"} · Checkpoint ${stage} of 4`;
  byId("advance").disabled = paused;
  byId("advance").textContent = stage === 4 ? "Play again" : "Next checkpoint";
  byId("pause").textContent = paused ? "Resume" : "Pause";
}
function banner() {
  clearTimeout(bannerTimer);
  byId("banner").hidden = true;
  if (quiet) return;
  byId("banner").textContent = "Summit Run  ·  " + byId("progress").textContent;
  byId("banner").hidden = false;
  bannerTimer = setTimeout(() => { byId("banner").hidden = true; }, 4000);
}
byId("advance").onclick = () => { stage = (stage + 1) % 5; gameState(); banner(); };
byId("pause").onclick = () => { paused = !paused; gameState(); };

function notifications() {
  const label = long ? "Benachrichtigungen vorübergehend stummschalten" : "Silence notifications";
  show("flyout", "Notifications", `<h2>Notifications</h2>
    ${dismissed ? "<p>No new notifications</p>" : `<article><strong>Calendar</strong>
    <p>North Ridge walk starts at 7:30 AM tomorrow.</p><button id="clear">Dismiss</button></article>`}
    <button id="quiet" aria-pressed="${quiet}">${label}</button><p id="notice" role="status"></p>`, "#quiet");
  function sync() {
    byId("quiet").setAttribute("aria-pressed", String(quiet));
    byId("notice").textContent = quiet ? "Quiet hours on. Banners silenced." : "Banners enabled.";
    document.querySelector("#tray [data-tray=alerts]").classList.toggle("badge", !quiet && !dismissed);
  }
  sync();
  byId("quiet").onclick = () => { quiet = !quiet; if (quiet) byId("banner").hidden = true; sync(); };
  if (!dismissed) byId("clear").onclick = () => { dismissed = true; notifications(); };
}
function sound() {
  show("flyout", "Sound", `<h2>Sound</h2>
    <label>Output device<select id="output">${outputs.map(name => `<option>${name}</option>`).join("")}</select></label>
    <div id="device" role="status"></div>
    <label>Volume <output id="level">${volume}</output>
    <input type="range" min="0" max="100" value="${volume}" id="volume"></label>`, "#output");
  byId("output").selectedIndex = output;
  byId("device").textContent = outputs[output];
  byId("output").onchange = event => {
    output = event.target.selectedIndex;
    byId("device").textContent = outputs[output];
  };
  byId("volume").oninput = event => { byId("level").value = volume = event.target.valueAsNumber; };
}
function clock() {
  show("flyout", "Clock", `<time>7:42 AM</time><p>Saturday, June 12, 2027</p><button id="clockOK">Close</button>`);
  byId("clockOK").onclick = dismiss;
}
byId("view").onchange = event => {
  const large = event.target.selectedIndex === 1;
  byId("applets").classList.toggle("large", large);
  byId("applets").querySelectorAll("span").forEach((label,i) => {
    label.textContent = (large ? ["Sound","Notifications"] : ["Hardware and Sound","System and Security"])[i];
  });
};
byId("guide").onclick = () => box("ConcordNT · Desktop simulation", "Keyboard guide",
  "Ctrl+Space opens Start. Ctrl+Shift+Space opens Run. F6 switches windows. Tab moves between controls and Escape returns to your app. All actions are simulated. Use only fictional text. Reload to reset.");
byId("start").onclick = byId("find").onclick = start;
byId("switch").onclick = switcher;
document.addEventListener("click", event => {
  const button = event.target.closest("button");
  if (!button) return;
  const {open, task, tray, failure} = button.dataset;
  if (open) activate(open);
  if (task) active === task ? hide(task, false) : activate(task);
  if (tray) ({sound, clock, alerts:notifications, run:runBox})[tray]();
  if (failure !== undefined) failedLaunch();
});
document.addEventListener("keydown", event => {
  if (event.isComposing || event.repeat || overlay.open) return;
  if (event.ctrlKey && event.code === "Space") { event.preventDefault(); event.shiftKey ? runBox() : start(); }
  if (event.key === "F6") { event.preventDefault(); switcher(); }
  if (event.ctrlKey && event.key === "s" && active === "editor") { event.preventDefault(); save(); }
});
document.querySelector("#tray [data-tray=alerts]").classList.add("badge");
gameState();
activate("editor");
