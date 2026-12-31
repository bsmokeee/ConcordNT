// SPDX-License-Identifier: MIT
"use strict";

// The complete, fictional key space. Paths only identify items in this list.
(() => {
  const user = {name:"HKEY_CURRENT_USER"};
  const software = {name:"Software", parent:user};
  const example = {name:"ConcordStudy", parent:software, values:[
    {name:"Greeting", data:"Trail map"},
    {name:"LastView", data:"Trail notes"}
  ]};
  const keys = [user, software, example, {name:"Restricted", parent:software, denied:true}];
  const tree = byId("regTree"), values = byId("regValues"), address = byId("regAddress");
  const message = byId("regMessage"), modify = byId("regModify");
  let current, selected, copied, lastHit, query = "";

  function reveal(key, item = null, focus = true) {
    for (let ancestor = key.parent; ancestor; ancestor = ancestor.parent) ancestor.expanded = true;
    for (const row of keys) {
      row.button.hidden = !!row.parent && (row.parent.button.hidden || !row.parent.expanded);
      row.button.tabIndex = row === key ? 0 : -1;
      row.button.setAttribute("aria-selected", String(row === key));
      if (row.child) row.button.setAttribute("aria-expanded", String(!!row.expanded));
    }
    lastHit = null;
    current = key;
    address.value = current.path;
    message.textContent = "Simulation · Changes stay in this page";
    values.replaceChildren();
    selected = null;
    modify.disabled = !key.values;
    byId("regEmpty").hidden = !!key.values;
    for (const value of key.values || []) {
      const line = document.createElement("button");
      line.setAttribute("role","option");
      line.className = "regColumns";
      for (const text of [value.name, "REG_SZ", value.data]) {
        const cell = document.createElement("span");
        cell.textContent = text;
        line.append(cell);
      }
      line.onclick = () => select(value);
      line.ondblclick = edit;
      value.button = line;
      values.append(line);
    }
    if (key.values) select(item || key.values[0], false);
    if (focus) (item || key).button.focus();
  }

  function select(value, focus = true) {
    lastHit = null;
    selected = value;
    for (const row of current.values) {
      row.button.tabIndex = row === value ? 0 : -1;
      row.button.setAttribute("aria-selected", String(row === value));
    }
    if (focus) value.button.focus();
  }

  // Back always returns to the caller, including errors opened from the address bar.
  function modal(title, html, target, origin) {
    overlayBack = () => { overlay.close(); origin.focus(); };
    show("box regBox",title,`<h2>${title}</h2>${html}`,target);
    byId("regBack").onclick = dismiss;
  }
  function notice(title, text, origin) {
    modal(title,`<article>${text}</article><div class="actions">
      <button class="action" id="regBack">OK</button></div>`,"#regBack",origin);
  }
  function enter(key, origin) {
    if (key.denied) return notice("Access denied","This simulated key cannot be opened.",origin);
    reveal(key);
  }
  function toggle(key) {
    if (key.child) key.expanded = !key.expanded;
    enter(key, current.button);
  }

  for (const key of keys) {
    key.path = (key.parent?.path || "Computer") + "\\" + key.name;
    key.child = keys.find(other => other.parent === key);
    key.level = (key.parent?.level || 0) + 1;
    const siblings = keys.filter(other => other.parent === key.parent);
    const line = key.button = document.createElement("button");
    line.setAttribute("role","treeitem");
    line.setAttribute("aria-level", key.level);
    line.setAttribute("aria-posinset", siblings.indexOf(key) + 1);
    line.setAttribute("aria-setsize", siblings.length);
    line.innerHTML = `<span aria-hidden="true"></span>${icon("files")}${key.name}`;
    line.onclick = event => {
      if (event.target === line.firstElementChild || event.detail === 0) toggle(key);
      else enter(key, current.button);
    };
    line.ondblclick = event => {
      if (key.child && event.target !== line.firstElementChild) toggle(key);
    };
    tree.append(line);
  }

  function move(event, rows, row, visit) {
    const i = rows.indexOf(row);
    const positions = {ArrowDown:i+1, ArrowUp:i-1, Home:0, End:rows.length-1};
    if (!Object.hasOwn(positions, event.key)) return;
    event.preventDefault();
    const target = rows[positions[event.key]];
    if (target) visit(target);
  }
  tree.onkeydown = e => {
    if (e.key === "ArrowRight") {
      e.preventDefault();
      if (current.child) current.expanded ? reveal(current.child) : toggle(current);
    } else if (e.key === "ArrowLeft") {
      e.preventDefault();
      if (current.expanded) toggle(current);
      else if (current.parent) reveal(current.parent);
    } else {
      move(e, keys.filter(k => !k.button.hidden), current, key => enter(key, current.button));
    }
  };
  values.onkeydown = e => {
    if (e.key === "Enter") { e.preventDefault(); edit(); }
    else move(e, current.values, selected, select);
  };
  address.onkeydown = e => {
    if (e.isComposing) return;
    if (e.key === "Escape") reveal(current);
    if (e.key !== "Enter") return;
    e.preventDefault();
    const path = address.value.trim().toLowerCase();
    const key = keys.find(k => k.path.toLowerCase() === path);
    if (key) enter(key, address);
    else notice("Address unavailable","Enter a complete simulated key name starting with Computer.",address);
  };
  byId("regCopy").onclick = () => {
    copied = current;
    byId("regRecall").disabled = false;
    message.textContent = "Page copy · " + copied.path;
    address.value = copied.path;
    address.select();
  };
  byId("regRecall").onclick = () => reveal(copied);

  const actions = label => `<div class="actions"><button id="regOK" class="action">${label}</button>
    <button class="action" id="regBack">Cancel</button></div>`;
  function submit(field, accept) {
    byId("regOK").onclick = accept;
    field.onkeydown = e => {
      if (e.key !== "Enter" || e.isComposing || byId("regOK").disabled) return;
      e.preventDefault();
      accept();
    };
    field.select();
  }
  function edit() {
    const item = selected;
    modal("Edit String",`<article><label>Value name<input readonly id="regName"></label>
      <label>Value data<input id="regData" maxlength="80" autocomplete="off" spellcheck="false"></label>
      </article>${actions("OK")}`,"#regData",item.button);
    byId("regName").value = item.name;
    const data = byId("regData");
    data.value = item.data;
    submit(data, () => {
      item.data = data.value;
      dismiss();
      reveal(current, item);
    });
  }
  modify.onclick = edit;

  function find() {
    const origin = document.activeElement;
    modal("Find",`<article><label>Find what<input id="regQuery" maxlength="80" autocomplete="off"></label>
      Search the simulated keys, value names and data.</article>${actions("Find Next")}`,"#regQuery",origin);
    const field = byId("regQuery");
    field.value = query;
    field.oninput = () => { byId("regOK").disabled = !field.value.trim(); };
    field.oninput();
    submit(field, () => {
      query = field.value.trim();
      dismiss();
      next(true);
    });
  }
  function next(fromStart = false) {
    if (!query) return find();
    const rows = keys.flatMap(key => [key, ...(key.values || [])]);
    const start = fromStart ? 0 : rows.indexOf(lastHit || selected || current) + 1;
    const matches = text => text.toLowerCase().includes(query.toLowerCase());
    const hit = rows.slice(start).find(row => matches(row.name) || (row.data && matches(row.data)));
    if (!hit) return notice("Registry Editor","Finished searching the simulation.",document.activeElement);
    if (keys.includes(hit)) enter(hit, document.activeElement);
    else reveal(keys.find(key => key.values?.includes(hit)), hit);
    lastHit = hit;
  }
  byId("regFind").onclick = find;
  byId("regNext").onclick = () => next();
  byId("registry").addEventListener("keydown", e => {
    if (e.isComposing || e.repeat) return;
    if (e.ctrlKey && e.key.toLowerCase() === "f") { e.preventDefault(); find(); }
    if (e.key === "F3") { e.preventDefault(); next(); }
  });
  function reset() {
    query = "";
    for (const key of keys) key.expanded = false;
    reveal(user, null, false);
  }
  document.querySelector("#registry .close").addEventListener("click", reset);
  reset();
})();
