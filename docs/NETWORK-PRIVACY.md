# F04 · Network privacy from first boot

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/89#issuecomment-8245655060) · [Trust boundaries](SECURITY-DESIGN.md) · [Settings inventory](HARDWARE-CAPABILITIES.md) · [Explorer privacy](../tests/d14/README.md)

**Design only.** The target is no unsolicited sharing of personal data. Every proposed control and browser result in this document is untested. No service, list, certificate, browser modification or host configuration is included. [#89](https://github.com/bsmokeee/ConcordNT/issues/89) remains open for implementation and validation.

## Defaults and ownership

Start local protection before exposing a network interface or starting networked applications. Permit ordinary user-directed work and game networking under the default profile. Keep advertising IDs, unsolicited analytics, crash uploads, automatic sample submission and cloud sync off. Never make disabling protection a condition of Power Mode. [#90](https://github.com/bsmokeee/ConcordNT/issues/90) owns file scanning.

| Layer | Candidate and decision | Boundary to prove |
| --- | --- | --- |
| Host | Evaluate the distribution's [Linux firewall](https://documentation.ubuntu.com/server/how-to/security/firewalls/) and the [firewalld](https://firewalld.org/documentation/concepts.html) provider already considered in #86. Select one rule owner. Default new interfaces to the restricted profile | Deny unsolicited inbound IPv4 and IPv6. Permit responses to allowed flows and narrowly scoped address assignment, neighbor discovery and [essential ICMPv6](https://www.rfc-editor.org/rfc/rfc4890.html) including path MTU signaling. Keep forwarding and unsolicited sharing off. Test each family independently |
| App | A native launcher binds a verified registration, user, launch generation and process group before execution. [Unit IP filtering](https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html) is a candidate for direct traffic | Require effective kernel support and independent readback. Unit membership alone cannot account for shared services. [B03 profile locks](../tests/b03/README.md) protect state and supply no network authority |
| Resolver | Classify known advertising, tracker, phishing and malware names locally before sending permitted queries upstream | Protect clients using the system resolver. Record each link's effective resolver and VPN ownership. Keep distinct policies and caches separate. Do not claim coverage of other paths |
| Browser | Evaluate the browser's own [declarative content rules](https://developer.mozilla.org/en-US/docs/Mozilla/Add-ons/WebExtensions/API/declarativeNetRequest) for same-host resources where supported | A hostname filter sees no URL paths. An independent [browser DNS setting](https://support.mozilla.org/en-US/kb/dns-over-https) may change coverage. Show the effective layer. No silent trust root, TLS interception or weakened browser privacy |

Only a narrow native policy service may change protections under [F01 B04](SECURITY-DESIGN.md). The applet submits a typed choice tied to a fresh object, scope and policy revision. Reject arbitrary rules, client claims of privilege and stale approvals. Validate the calling session and authorization on every change. Keep the previous verified rules active during replacement. If protection cannot be established at boot, retain restricted connectivity and offer local recovery. An unavailable service must never imply successful installation of a rule.

### Outbound choices

1. **Default.** Permit ordinary outbound work subject to system restrictions, app denials and local filtering. Show unverified attribution as Unknown. A shared helper or unknown client never inherits an app's special allow decision. User-selected services can still receive user data.
2. **Ask first.** Require affirmative permission for new outbound scopes, including unknown callers. Preserve only essential, documented system flows. Bind decisions to the verified app identity, destination scope, network profile and lifetime. Treat material updates and network changes as reasons to reevaluate. Timeout leaves the request denied.
3. **Offline for this app.** Deny external communication in both directions across IPv4 and IPv6, including child processes and network requests handed to a broker. Preserve only documented local IPC with verified mediation. This restriction takes priority over destination exceptions. Revoke existing connections and pending work, then verify. If completeness is uncertain, display “Offline unconfirmed” and decline a requested offline launch. An existing process may require a user-approved restart after saving work.

Use the same contract for ELF and supported Windows clients. Never identify an app by filename, PID alone or the shared Wine executable. Isolate separately governed prefixes and helpers. A broker must act with the originating client's restrictions and authenticate that client. Without reliable attribution, deny the delegated request for restricted clients or isolate the entire group. If neither is possible, keep the feature unavailable for that combination. A product cannot report an offline app based on its main process alone.

## Local rules and recovery

- Review each source's licensing, upkeep, categories, false positives and update channel before adoption. No list or remote reputation provider is approved here. Ship an authenticated base set through the reviewed update path. Download common versions without per-site requests, device IDs or browsing history.
- Check authenticity, version, expiry, size and format before activation. Parse in a resource-limited unprivileged worker. Reject malformed or stale updates. Stage and validate a whole generation, including known allow and block cases, before an atomic switch. Retain the last verified usable set. On failure keep protections in force and display the stale or degraded state. If none is usable, stop affected resolution and explain recovery. Never silently switch to an unfiltered resolver.
- A temporary exception requires a deliberate choice for an exact name, category, identifiable client and duration. If that scope cannot be enforced, decline the exception. Show the expiry and affected protection. No general safety-category override. Undo, expiration or uncertain time closes the exception and retires associated cached decisions. Recheck after restart and resume. Verify both restored blocking and unrelated access.
- On provider change or uncertain completion, re-read the effective state before further edits. Restore only a known prior configuration that still belongs to the same operation and remains allowed. Preserve a newer administrator edit. Expose unresolved changes with the last verified state and an explicit recovery action.

## What leaves the machine

These are proposed policy limits. Exact operators, endpoints, legal terms, retention and protocol metadata require review before enabling each integration. Unknown provider retention must be shown as unknown. Local deletion cannot erase another party's records.

| Recipient and purpose | Possible disclosure | Local retention and control | When disabled |
| --- | --- | --- | --- |
| Local network for link setup | Link address, address request, timing, optional host name | Live lease only where practical. Omit identifying host labels. User can disconnect | Network unavailable |
| [DNS resolver](https://www.rfc-editor.org/rfc/rfc9076.html) for permitted lookups | Source address, requested names and timing | Bounded cache by policy and network, no history upload. Clear on scope change | Name resolution unavailable without a configured provider |
| Configured time service | Address, clock information and timing | Keep synchronization status only. Allow manual configuration | Warn about untrusted time and defer time-sensitive permissions or updates |
| Connectivity check service | Address, network state and timing | Off until chosen. Keep current result only, no identifiers | Reachability unknown, manual portal discovery |
| OS, app and filtering update mirrors | Address, timing, artifact, architecture and version request | Keep verified version and outcome. Offer documented schedules and manual checks. No personal file inventory | Warn of stale protection and missed fixes |
| Reputation, cloud, crash and diagnostic providers | A query can identify a site or file. Reports may contain private content | Online reputation, uploads and sync off. Local reports only. Require redaction, recipient and retention preview, and explicit send for each diagnostic | Local checks remain. Remote verdict and sync unavailable |
| User-chosen sites, games, accounts and VPN provider | Address or relay, timing, sign-in, submitted content and fingerprint | App-specific retention disclosed separately. Revoke network access independently of account sign-out | Online features unavailable, prior disclosures persist |

The network operator can still observe connection metadata. Encrypted DNS changes who sees the query. A VPN shifts trust to its operator. Evaluate a separate optional [Tor Browser](https://support.torproject.org/tor-browser/security/using-tb-safely/) session with its supported defaults. Keep it separate from ordinary applications, game traffic and automatic document opening. Signing in or supplying identifying details can reveal identity. Never promise complete anonymity, comprehensive ad removal or protection against a compromised host.

## Control Panel and evidence

Use Windows 10 conventions for the [#41](https://github.com/bsmokeee/ConcordNT/issues/41) view under #83 and #88 W08.06/W13.02. Show requested and effective policy, current network, app or Unknown, destination, rule source, reason, expiry and available recovery. Restrict details to the authorized user. Default to per-session counters and a bounded, erasable, local in-memory event view. Exclude payloads, full URLs and query histories. Hide private fields on lock or session switch. Queue full-screen notices in the notification center without taking focus, hooking the game or pausing work. Test keyboard-only operation, accessible status, denial, expiry, undo and focus return.

### Isolated test plan

Use disposable accounts and original clients on an isolated synthetic network with no external route. Include a controlled resolver, dual-stack peers, synthetic sites, update mirror and test VPN. Check outcomes at the client, policy layer and intended receiver. An absent observation with broken instrumentation is inconclusive. Never use personal traffic, credentials, protected games or private accounts.

| Cases to run | Required evidence |
| --- | --- |
| Clean boot, idle, app launch, offline editing, update and offline game | Reconcile every destination with the inventory, declared purpose and attribution. Flag unexplained traffic. Compare against the Explorer-specific #62 scope separately |
| Both IP families, trusted and new interfaces, VPN transitions | Allowed request and return traffic work. Unsolicited inbound and denied outbound do not arrive. Check essential networking, exceptions and revocation of existing flows |
| Native and Windows clients, children, helper, shared broker, unknown identity | Matched online control reaches the synthetic receiver. Offline client and descendants cannot communicate through direct or brokered paths. Unrelated allowed client remains usable. Repeat after relaunch, reboot and lost authorization |
| Corrupt or expired update, lost resolver or service, interrupted activation, legitimate site broken | Verify fallback, visible limitations, scoped exception, expiration, local repair and restored protection. Keep all failed attempts |
| Every proposed browser and version | Cross system and browser-managed DNS, VPN on/off and same-host versus separate-host content. Include known ads and blinded legitimate lookalikes. Check both delivery and visibility, required page functions, recovery and accessibility |

Record browser version, policy and network path, fixture ID, expected decision, actual request receipt, rendered outcome, reason, breakage and recovery. Publish counts and denominators for correct blocks, correct allows, misses, false positives and functional failures. Distinguish a hidden element from a prevented network transfer. Empty cells stay untested. Use [#13](PERFORMANCE-METHODOLOGY.md) for paired latency, CPU, RAM and frame-time impact with equivalent protections and fixed fixtures. Retain regressions, missing observations and uncertainty. Publish only sanitized evidence.

I used Codex for this proposal. Google Antigravity suggested non-interrupting decisions and GitHub Copilot suggested blinded legitimate lookalikes. No upstream code, list or asset was imported. Implementation, provider qualification and production approval remain outstanding.
