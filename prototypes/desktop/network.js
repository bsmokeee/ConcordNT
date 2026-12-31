// SPDX-License-Identifier: MIT
"use strict";

// A fictional adapter. Nothing leaves the page or survives reload.
(() => {
  const automatic = {
    ip:"192.0.2.42", mask:"255.255.255.0", gateway:"192.0.2.1",
    preferred:"192.0.2.53", alternate:"", metric:"25"
  };
  let applied = {...automatic, autoIP:true, autoDNS:true, autoMetric:true};
  const link = byId("ethernetLink");
  const actions = `<div class="actions"><button class="action" id="accept">OK</button>
    <button class="action" id="back">Cancel</button></div>`;
  const close = `<div class="actions"><button class="action" id="back">Close</button></div>`;

  function sheet(title, body, back, focus) {
    overlayBack = back;
    show("box networkSheet", title, `<h2>${title}</h2>${body}`, focus);
    byId("back").onclick = dismiss;
    if (byId("networkError")) overlay.querySelector("article").oninput = () => {
      byId("networkError").textContent = "";
      for (const input of overlay.querySelectorAll("[aria-invalid]")) {
        input.removeAttribute("aria-invalid");
        input.removeAttribute("aria-describedby");
      }
    };
  }

  function statusPage(focus = "#details", back = null) {
    sheet("Ethernet Status", `<article>
      <fieldset><legend>Connection</legend>
        <dl><dt>IPv4 connectivity</dt><dd>Study network</dd>
        <dt>Media state</dt><dd>Enabled</dd><dt>Speed</dt><dd>1.0 Gbps</dd></dl>
        <button class="action" id="details">Details…</button>
      </fieldset>
      <fieldset><legend>Activity · Simulation</legend><dl><dt>Sent</dt><dd>24,576 bytes</dd><dt>Received</dt><dd>81,920 bytes</dd></dl></fieldset>
      <button class="action" id="properties">Properties</button>
    </article>${close}`, back, focus);
    byId("details").onclick = () => details(back);
    byId("properties").onclick = () => properties(() => statusPage("#properties", back));
  }

  function details(back) {
    const ip = applied.autoIP ? automatic : applied;
    const dns = applied.autoDNS ? automatic : applied;
    // All interpolated numbers passed canonical decimal validation before commit.
    sheet("Network Connection Details", `<article>
      <dl><dt>Description</dt><dd>Ridgeway Ethernet Adapter</dd>
      <dt>DHCP enabled</dt><dd>${applied.autoIP ? "Yes" : "No"}</dd>
      <dt>IPv4 address</dt><dd id="currentIP">${ip.ip}</dd>
      <dt>IPv4 subnet mask</dt><dd>${ip.mask}</dd>
      <dt>IPv4 default gateway</dt><dd>${ip.gateway || "None"}</dd>
      <dt>IPv4 DNS servers</dt><dd id="currentDNS">${[dns.preferred,dns.alternate].filter(Boolean).join(", ")}</dd>
      <dt>Interface metric</dt><dd id="currentMetric">${applied.autoMetric ? "Automatic" : applied.metric}</dd></dl>
    </article>${close}`, () => statusPage("#details", back), "#back");
  }

  // Each dialog edits its own flat copy. Only the outer OK applies the draft.
  function properties(back = null, draft = {...applied}) {
    sheet("Ethernet Properties", `<article>
      <p>Connect using</p><div class="adapter">${icon("network")} Ridgeway Ethernet Adapter</div>
      <label>This connection uses the following items
        <select id="bindings" size="3">
          <option selected>Internet Protocol Version 4 (TCP/IPv4)</option>
          <option disabled>Internet Protocol Version 6 (TCP/IPv6)</option>
        </select>
      </label>
      <button class="action" id="ipv4">Properties</button>
      <p>OK applies changes to this simulated connection only.</p>
    </article>${actions}`, back, "#bindings");
    const open = () => general(draft, () => properties(back, draft));
    byId("ipv4").onclick = open;
    byId("bindings").onkeydown = event => {
      if (event.key === "Enter") { event.preventDefault(); open(); }
    };
    byId("accept").onclick = () => { applied = draft; dismiss(); };
  }

  function number(value) {
    if (!/^(?:0|[1-9]\d{0,2})(?:\.(?:0|[1-9]\d{0,2})){3}$/.test(value)) return null;
    const bytes = value.split(".").map(Number);
    if (bytes.some(b => b > 255)) return null;
    return bytes.reduce((n,b) => n * 256 + b, 0);
  }

  function address(value) {
    const first = Number(value.split(".")[0]);
    return number(value) !== null && first > 0 && first < 224 && first !== 127;
  }

  function check(v) {
    if (!v.autoIP) {
      if (!address(v.ip)) return ["ip","Enter a unicast IPv4 address with four decimal parts."];
      const mask = number(v.mask);
      const host = (~mask) >>> 0;
      if (mask === null || mask === 0 || host < 3 || (host & (host + 1))) {
        return ["mask","Use a contiguous subnet mask from /1 to /30 in this study."];
      }
      const usable = n => (n & host) !== 0 && (n & host) !== host;
      const ip = number(v.ip);
      if (!usable(ip)) return ["ip","Choose a host address inside the subnet."];
      if (v.gateway) {
        const gateway = number(v.gateway);
        if (!address(v.gateway) || !usable(gateway) || ip === gateway || (ip & mask) !== (gateway & mask)) {
          return ["gateway","Use another host on this subnet or leave the gateway empty."];
        }
      }
    }
    if (!v.autoDNS) {
      if (!address(v.preferred)) return ["preferred","Enter the preferred DNS server's IPv4 address."];
      if (v.alternate && (!address(v.alternate) || v.alternate === v.preferred)) {
        return ["alternate","Enter a different DNS server address or leave this field empty."];
      }
    }
  }

  function fail(id, message) {
    const input = byId(id);
    byId("networkError").textContent = message;
    input.setAttribute("aria-invalid","true");
    input.setAttribute("aria-describedby","networkError");
    input.focus();
    input.select();
  }

  function general(parent, back, v = {...parent}, focus = null) {
    const row = (id, title) => `<label>${title}<input id="${id}" type="text" maxlength="15"
      autocomplete="off" spellcheck="false"></label>`;
    const mode = (name, title, article = "") => `<label><input name="${name}" id="${name}" type="radio"> Obtain ${article}${title} automatically</label>
      <label><input name="${name}" id="${name}Manual" type="radio"> Use the following ${title}</label>`;
    sheet("Internet Protocol Version 4 (TCP/IPv4) Properties", `<article>
      <fieldset><legend>IP address</legend>${mode("autoIP","IP address","an ")}
        <div id="ipRows">${row("ip","IP address") + row("mask","Subnet mask") + row("gateway","Default gateway")}</div>
      </fieldset>
      <fieldset><legend>DNS</legend>${mode("autoDNS","DNS server addresses")}
        <div id="dnsRows">${row("preferred","Preferred DNS server") + row("alternate","Alternate DNS server")}</div>
      </fieldset>
      <div class="bottom"><span id="networkError" role="alert"></span>
        <button class="action" id="advanced">Advanced…</button></div>
    </article>${actions}`, back, "#autoIP");
    function bind(name, rows) {
      const sync = () => {
        byId(name).checked = v[name];
        byId(name + "Manual").checked = !v[name];
        for (const input of byId(rows).querySelectorAll("input")) {
          input.disabled = v[name];
          input.value = v[name] ? "" : v[input.id];
          input.oninput = () => { v[input.id] = input.value; };
        }
      };
      byId(name).onchange = byId(name + "Manual").onchange = () => {
        v[name] = byId(name).checked;
        sync();
      };
      sync();
    }
    bind("autoIP","ipRows");
    bind("autoDNS","dnsRows");
    byId(focus || (v.autoIP ? "autoIP" : "autoIPManual")).focus();
    byId("advanced").onclick = () => advanced(v, () => general(parent, back, v, "advanced"));
    byId("accept").onclick = () => {
      const error = check(v);
      if (error) return fail(...error);
      // Inactive fields can hold unvalidated text. Discard it on acceptance.
      if (v.autoIP) for (const id of ["ip","mask","gateway"]) v[id] = automatic[id];
      if (v.autoDNS) for (const id of ["preferred","alternate"]) v[id] = automatic[id];
      Object.assign(parent, v);
      dismiss();
    };
  }

  function advanced(v, back) {
    sheet("Advanced TCP/IP Settings", `<article>
      <fieldset><legend>IP settings</legend>
        <label><input id="autoMetric" type="checkbox"> Automatic metric</label>
        <label>Interface metric<input id="metric" type="text" inputmode="numeric" maxlength="4" autocomplete="off"></label>
      </fieldset>
      <span id="networkError" role="alert"></span>
    </article>${actions}`, back, "#autoMetric");
    const auto = byId("autoMetric"), metric = byId("metric");
    auto.checked = metric.disabled = v.autoMetric;
    metric.value = v.metric;
    auto.onchange = () => { metric.disabled = auto.checked; };
    byId("accept").onclick = () => {
      if (!auto.checked && !/^[1-9]\d{0,3}$/.test(metric.value)) {
        return fail("metric","Use a metric from 1 to 9999 in this study.");
      }
      v.autoMetric = auto.checked;
      if (!auto.checked) v.metric = metric.value;
      dismiss();
    };
  }

  function menu() {
    const r = link.getBoundingClientRect();
    show("popup", "Ethernet", '<button id="statusMenu">Status</button><button id="propertiesMenu">Properties</button>');
    overlay.style.setProperty("--left", r.left + 25 + "px");
    overlay.style.setProperty("--top", r.bottom + "px");
    byId("statusMenu").onclick = () => statusPage();
    byId("propertiesMenu").onclick = () => properties();
  }
  link.oncontextmenu = e => { e.preventDefault(); if (!overlay.open) menu(); };
  link.onkeydown = e => {
    if (e.key === "ContextMenu" || (e.shiftKey && e.key === "F10")) {
      e.preventDefault();
      menu();
    }
  };
  function restore(button) {
    return () => { overlay.close(); button.focus(); };
  }
  link.onclick = () => statusPage();
  byId("linkStatus").onclick = e => statusPage("#details", restore(e.currentTarget));
  byId("linkProperties").onclick = e => properties(restore(e.currentTarget));
})();
