// SPDX-License-Identifier: MIT
"use strict";

// Literal aliases are the entire launch surface. Never interpret a path or a command.
const launchers = [
  ...utilities.map(id => [apps[id].command, apps[id].name, id]),
  ["notepad", "Trail notes.txt", "editor"],
  ["explorer", "Documents", "files"],
  ["control", "Control Panel", "panel"],
  ["Summit Run", "Summit Run", "game"],
];
let lastRun = "";

function runBox(value = lastRun, range = [0, value.length]) {
  overlayBack = null;
  show("run box", "Run", `<h2>${icon("run")} Run</h2><article>
    <p>Type the name of an app in this simulation.</p>
    <label>Open <input id="command" spellcheck="false" autocomplete="off"></label>
    </article><div class="actions"><button class="action" id="runOK">OK</button>
    <button class="action" id="runCancel">Cancel</button>
    <button class="action" id="browse">Browse…</button></div>`, "input");
  const field = byId("command");
  field.value = value;
  field.setSelectionRange(...range);
  const update = () => { byId("runOK").disabled = !field.value.trim(); };
  field.oninput = update;
  update();
  function submit() {
    const raw = field.value.trim();
    if (!raw) return;
    const term = raw.replace(/^"([^"]+)"$/, "$1").toLowerCase();
    const item = launchers.find(([alias]) => alias.toLowerCase() === term);
    if (item) {
      lastRun = item[0];
      activate(item[2]);
      return;
    }
    const original = field.value;
    const correct = () => runBox(original);
    box("Run", "This name is unavailable in the simulation.",
      "Check the spelling or use Browse to choose a simulated app.", [["OK", correct]]);
    overlayBack = correct;
  }
  byId("runOK").onclick = submit;
  field.onkeydown = event => {
    if (event.key !== "Enter" || event.isComposing) return;
    event.preventDefault();
    submit();
  };
  byId("runCancel").onclick = dismiss;
  byId("browse").onclick = () => {
    const previous = field.value;
    const offsets = [field.selectionStart, field.selectionEnd];
    show("box", "Browse", `<h2>Browse</h2><article>
      <label>Simulated apps<select size="5" id="choices">${launchers.map(([alias, name]) =>
        `<option value="${alias}">${name} — ${alias}</option>`).join("")}</select></label></article>
      <div class="actions"><button class="action" id="choose">Open</button>
      <button class="action" id="browseCancel">Cancel</button></div>`, "select");
    const choices = byId("choices");
    choices.selectedIndex = 0;
    overlayBack = () => runBox(previous, offsets);
    byId("browseCancel").onclick = dismiss;
    function choose() {
      if (!choices.value) return;
      overlayBack = null;
      runBox(choices.value);
    }
    byId("choose").onclick = choose;
    choices.onkeydown = event => {
      if (event.key === "Enter") { event.preventDefault(); choose(); }
    };
  };
}

const adapters = byId("adapters");
const ethernet = byId("ethernet");
function selectDevice(child, focus = true) {
  adapters.tabIndex = child ? -1 : 0;
  ethernet.tabIndex = child ? 0 : -1;
  adapters.setAttribute("aria-selected", String(!child));
  ethernet.setAttribute("aria-selected", String(child));
  if (focus) (child ? ethernet : adapters).focus();
}
function expand(value) {
  adapters.setAttribute("aria-expanded", String(value));
  byId("interfaces").hidden = !value;
}
function resetTree() {
  expand(false);
  selectDevice(false, false);
}
resetTree();
adapters.onclick = event => {
  if (ethernet.contains(event.target)) return selectDevice(true);
  selectDevice(false);
  expand(byId("interfaces").hidden);
};
ethernet.ondblclick = deviceProperties;
adapters.onkeydown = event => {
  const child = event.target === ethernet;
  const collapsed = byId("interfaces").hidden;
  switch (event.key) {
  case "ArrowRight":
    if (collapsed) expand(true);
    else selectDevice(true);
    break;
  case "ArrowDown": if (!collapsed) selectDevice(true); break;
  case "ArrowLeft":
    if (child) selectDevice(false);
    else expand(false);
    break;
  case "ArrowUp": selectDevice(false); break;
  case "Enter":
    if (child) deviceProperties();
    else expand(collapsed);
    break;
  case "F10":
    if (!event.shiftKey) return;
    deviceMenu();
    break;
  case "ContextMenu": deviceMenu(); break;
  default: return;
  }
  event.preventDefault();
};
adapters.oncontextmenu = event => {
  event.preventDefault();
  if (overlay.open) return;
  selectDevice(ethernet.contains(event.target));
  deviceMenu();
};
byId("deviceAction").onclick = deviceMenu;
function deviceMenu() {
  const selected = ethernet.tabIndex === 0 ? ethernet : adapters;
  const r = selected.getBoundingClientRect();
  const label = selected === ethernet ? "Properties" : byId("interfaces").hidden ? "Expand" : "Collapse";
  show("popup", "Action", `<button>${label}</button>`);
  overlay.style.setProperty("--left", r.left + 25 + "px");
  overlay.style.setProperty("--top", r.bottom + "px");
  overlay.querySelector("button").onclick = () => {
    if (selected === ethernet) return deviceProperties();
    expand(byId("interfaces").hidden);
    dismiss();
  };
}

function deviceProperties() {
  show("box properties", "Ridgeway Ethernet Adapter Properties", `
    <h2>Ridgeway Ethernet Adapter Properties</h2>
    <div role="tablist" aria-label="Device properties">
      <button role="tab" id="generalTab" aria-controls="generalPage">General</button>
      <button role="tab" id="driverTab" aria-controls="driverPage">Driver</button>
    </div>
    <article id="generalPage" role="tabpanel" aria-labelledby="generalTab" tabindex="0">
      ${icon("manager")} Ridgeway Ethernet Adapter
      <p>Device type　 Network adapters</p><p>Manufacturer　 Ridgeway Labs</p>
      <fieldset><legend>Device status</legend>This fictional adapter is working in the simulation.</fieldset>
    </article>
    <article id="driverPage" role="tabpanel" aria-labelledby="driverTab" tabindex="0" hidden>
      <strong>Ridgeway Ethernet Adapter</strong>
      <p>Driver provider　 Ridgeway Labs<br>Driver date　 6/10/2026<br>Driver version　 1.2.0.0</p>
      <div><button class="action" disabled>Update Driver</button>
      <button class="action" disabled>Roll Back Driver</button></div>
      <p>Driver changes are unavailable in this simulation.</p>
    </article>
    <div class="actions"><button class="action" id="propertiesOK">OK</button>
      <button class="action" id="propertiesCancel">Cancel</button></div>`);
  const tabs = [byId("generalTab"), byId("driverTab")];
  function choose(index) {
    tabs.forEach((tab, i) => {
      tab.tabIndex = index === i ? 0 : -1;
      tab.setAttribute("aria-selected", String(index === i));
      byId(tab.getAttribute("aria-controls")).hidden = index !== i;
    });
    tabs[index].focus();
  }
  tabs.forEach((tab, i) => {
    tab.onclick = () => choose(i);
    tab.onkeydown = event => {
      if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
      event.preventDefault();
      choose(event.key === "Home" ? 0 : event.key === "End" ? 1 : 1-i);
    };
  });
  choose(0);
  byId("propertiesOK").onclick = byId("propertiesCancel").onclick = dismiss;
}
