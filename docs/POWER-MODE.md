# E14 · Power Mode for games and productive work

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/91#issuecomment-8245579997) · [Device inventory](HARDWARE-CAPABILITIES.md) · [Measurement rules](PERFORMANCE-METHODOLOGY.md) · [Service boundaries](SECURITY-DESIGN.md)

**Design for review.** This is the first part of [#91](https://github.com/bsmokeee/ConcordNT/issues/91). No service, switch, device access or performance result is included. Every policy starts unqualified. The first implementation should discover capabilities read-only and report the current state. The first experiment on approved hardware should establish a matched Balanced baseline.

## What selecting Power Mode means

Keep the request active until the user changes it. Give the current work the best sustainable performance verified for this system within supported limits. A game needs consistent frame delivery and responsive input while a build needs correct output sooner. Either can suffer when the CPU, GPU and cooling system compete for the same power budget. Keeping every component busy would consume part of that budget.

For example, suppose a CPU-only policy shortens a clean build but the same setting leaves less power available to an integrated GPU during a game. Test the game and build separately and together. Admit the setting for builds only if it also passes concurrent-work and transition checks in its declared scope. Leave the game on the best verified combination for that workload. If no combination qualifies, show **Power Mode requested · Balanced active** only after confirming Balanced. When the effective state is unknown, say so.

### One switch, four answers

[Control Panel #41](https://github.com/bsmokeee/ConcordNT/issues/41) owns the switch under Power Options. Follow [#83](https://github.com/bsmokeee/ConcordNT/issues/83) and [#88](https://github.com/bsmokeee/ConcordNT/issues/88) W10.01. Use a Windows 10-style plan selector with Balanced and Power Mode, keyboard access, visible focus, Apply and Cancel. Before Apply, explain possible fan noise, heat and shorter battery life. Cancel discards an unsent change. After submission, returning is a separately authorized operation.

| Question | Visible answer | Required evidence |
| --- | --- | --- |
| What did I choose? | Requested mode and scope | Durable preference for the authorized user and policy scope |
| What took effect? | Effective state by device, with time of observation | Fresh provider read after the operation and checks of affected neighbors |
| What limits it? | Partial, unavailable, constrained or unknown, with a reason and next action | Provider, power source and current device observations. Show uncertainty if a cause is inferred |
| Did it help? | Measured result for a named workload or “No matching measurement” | A reviewed comparison for this configuration and conditions |

Keep unsupported devices in the list. Announce changes in text without taking focus. After refresh keep the selected device only if identity is still established. Test traversal, screen-reader names, error return, high DPI, translation and switching back to Balanced. Do not imply a global speed increase or expose another user's policy history.

Keep **Restore previous settings** distinct from selecting Balanced. If the original settings were custom, restoring them must never select a different stock plan. Selecting Balanced needs the same checks as any new policy. Record a competing edit as a conflict. Suspend automatic application for that group until the user makes a fresh selection, even after the power source recovers.

## Discover the complete machine

Start from [#86](https://github.com/bsmokeee/ConcordNT/issues/86) and repeat discovery for new classes, including devices with no known policy. Follow shared providers and physical dependencies. Two CPUs sharing one policy or two devices behind one powered hub may require a single decision. Deduplicate by the actual control and its scope. Retain a separate outcome for every affected device.

Record an opaque local device reference, attachment generation, service instance, driver and interface version, supported choices and units, access and restore capability, shared resources, current reading, time and provenance. Distinguish absent, denied, unknown, read-only and explicitly controllable. Record snapshot validity across restart and resume. Never publish stable identifiers, paths, addresses, private input or traffic. Pin the actual kernel, firmware, provider and driver documentation before admitting a control.

| Domain | Inspect with the native provider where supported | What could disqualify a faster result |
| --- | --- | --- |
| CPU, scheduler and cache | [CPUFreq](https://docs.kernel.org/admin-guide/pm/cpufreq.html) policy members, driver, governor, supported range, boost, effective frequency source, hybrid cores, cache sharing, NUMA, migration, background and interrupt work | A requested frequency can differ from the achieved clock. Check throughput, stalls, input and cooling together |
| GPU, display and accelerators | Active render and display paths, integrated or discrete GPU, VRAM, compute and video engines, queues, compositor time, refresh, VRR, frame pacing and shared power | Lower quality, dropped frames, throttling, memory contention or increased input latency |
| RAM and memory topology | Visible capacity, channels and affinity where exposed, bandwidth and latency, cache, paging, compression, allocation stalls and [memory pressure](https://docs.kernel.org/accounting/psi.html) | Eviction, OOM, added swap activity or loss of graphics bandwidth. Spare memory stays available |
| Board, buses and cooling | [Platform profile providers](https://docs.kernel.org/userspace-api/sysfs-platform_profile.html), chipset and PCIe negotiated links, firmware limits, [thermal zones and cooling state](https://docs.kernel.org/driver-api/thermal/sysfs-api.html), fan policy, heat soak | A custom platform profile may represent conflicting providers. Preserve it. Flag firmware-only controls. Never overwrite it with a guessed default |
| Ethernet, wireless and Bluetooth | Link state and rate, radio conditions, coexistence, link power state, [RSS, RPS, RFS, XPS](https://docs.kernel.org/networking/scaling.html), queue placement, offloads and interrupt distribution | Higher bulk throughput can increase loaded latency, jitter, loss, audio glitches or CPU contention |
| NVMe, SATA and removable media | Device topology, queues, scheduling, wake time, writeback, filesystem space, [I/O counters](https://docs.kernel.org/admin-guide/iostats.html) and pressure | Lost flush guarantees, checksum failures, stalls or a counter reset. Split observations across reattachment |
| USB, docks, hubs, input and audio | Parent power dependencies, [runtime power state](https://docs.kernel.org/power/runtime_pm.html), resume time, device reconnects, input consistency and audio underruns | Missing events, unstable resume, glitches, stalled input or simultaneous display loss |
| Supply and shared budgets | [Power source and capacity](https://docs.kernel.org/power/power_supply_class.html), adapter limits, battery charge and discharge, available power, heat and cooling headroom | Loss of AC, reduced adapter capacity, depleted battery, thermal limits or missing safety evidence |

These interfaces are discovery leads. Linux, driver and hardware protections retain final authority. Reject overclocking, firmware edits, voltage or memory timing changes, disabled thermal or power limits, weakened durability, firewall changes, malware-scanner exclusions and any reduction in game integrity controls. A failed performance target never authorizes an exception.

## Applying and restoring a policy

A future trusted native service owns changes under [F01 boundary B04](SECURITY-DESIGN.md). The applet passes a mode and a fresh selection reference. Neither the applet nor a Windows application supplies commands, device paths, permission claims or tuning values. Accept only typed operations with a reviewed provider contract. Keep one owner per shared control. Defer on conflicting sessions, holds or another policy manager. Restrict workload recognition to approved local app classifications. Unknown and concurrent workloads require a separately qualified common policy.

1. **Reconcile.** Recheck the user, current authorization, device identities, provider instance, revisions, conditions and the complete dependency group. A stored preference conveys no privilege. Require an independently readable current state and a supported way to restore it. Leave providers without safe concurrency or restoration guarantees read-only.
2. **Prepare.** Use an allowlisted configuration for this exact scope. Before the first change, persist the approved plan, prior values and provider revisions in a protected local recovery record. Define the order, dependencies and verified safe fallback. A grouped operation with an unknown member cannot start. Independent groups may remain partial.
3. **Apply.** Use the provider's conditional operation or documented exclusive ownership. A read followed by an unguarded write cannot exclude a competing change. Record each attempt, ownership receipt and resulting revision. Independently read the group and its neighbors. A timeout may follow a completed write. Stop dependent changes, show unconfirmed and reconcile without replay.
4. **Revert.** On failure or mode exit, walk owned changes in reverse dependency order. Restore only when the same device, service, ownership, revision and last applied value still match and the change remains authorized and safe. Check each result and adjacent controls. A failed check, intervening change or uncertain ownership leaves an unresolved entry. Preserve newer settings. Show what still needs attention. Never blindly write Balanced as a substitute for the prior state.
5. **Recover.** Require provider-enforced expiry or another independently verified safe fallback for service loss. Without it, exclude the change. On restart, resume, hotplug, user switch, game launch or exit, adapter or battery change, driver update and thermal events, invalidate obsolete plans and reconcile from fresh observations. Reapply only through a newly authorized plan when evidence still matches. Never replay the recovery record as commands. Keep the request visible through fallback. Suppress oscillation with provider limits and measured settling times. Safety transitions take precedence.

## Failure checks before hardware work

Use a disposable model with synthetic providers, injected failures and a record of attempted changes. For each scenario compare the requested mode, actual per-device values, readbacks, neighbor state, authorization decisions, recovery record and visible message.

The [combined test command](../tests/e14/README.md#run-all-simulated-checks) exercises parts of the first five scenarios in memory. It covers [blocked requests](../tests/e14/README.md#inspect-the-group-before-planning), [group failure](../tests/e14/README.md#stop-when-the-second-control-refuses), [missing replies](../tests/e14/README.md#reconcile-a-missing-reply), [AC disconnect](../tests/e14/README.md#keep-another-edit-when-ac-disconnects) and [stale ownership](../tests/e14/README.md#check-what-changed-behind-the-same-value). The table defines the required results. Persistent recovery, service and hardware behavior, visible UI feedback and full coverage of the remaining scenarios still need evidence.

| Scenario | Required result |
| --- | --- |
| Denied access, unsupported driver, missing limit evidence or custom profile | Identify the affected control and reason. No write to that group |
| A succeeds, B fails, C depends on B | C never starts. Revert A exactly once if still owned. Verify the prior values and unaffected neighbors |
| Reply lost before or after application, or crash before recording the receipt | Keep both possibilities open until independent reconciliation. No automatic retry. Recover only with proof of ownership |
| Start on AC in Balanced, apply Power, another authorized edit chooses efficiency, then AC disconnects | Retire the AC plan. Do not write either stale value. Preserve the competing edit, read the battery policy and report the actual state |
| Device vanishes and returns under the same name, or another writer changes a setting and changes it back | Attachment or revision differs even if the value matches. Reject the old restore and require fresh selection |
| Sleep, reboot, service loss, user switch or loss of authorization during each step | Confirm the independent fallback. No inherited authority, stale write or automatic success. Check persistence and a fresh authorized return separately |
| Game starts during a build, a dock is removed, then cooling limits the GPU | Reconcile shared resources. Apply only a verified combined policy. Record any partial state, input interruption and performance loss |
| Revert fails, readback differs or a neighboring device changes | Keep the unresolved record, halt dependent operations and expose the failure. Require explicit reconciliation before further tuning |

## How to decide whether Power Mode helps

Use [#13's method](PERFORMANCE-METHODOLOGY.md) and its [run manifest](../benchmarks/a09/run-manifest.template.json) for every attempt. The proposed comparison is **within ConcordNT** on the same dedicated, authorized bare-metal machine. Keep normal services and protections on. Separate PE and ELF results, defaults and matched settings, and cold versus warmed runs. No emulated or personal-PC result qualifies.

- **Freeze the plan first.** Pin builds, hardware inventory, drivers, firmware, policy variants, measurement tools, fixture hashes, correctness checks, power source, cooling, display quality, cache state, network peer, instrument error and stop conditions. Choose primary outcomes, tolerable regressions and meaningful effects from pilot noise, resolution and user impact before collecting comparisons. Retain all scheduled IDs, failures and missing readings with reasons.
- **Isolate each change.** Compare Balanced against each proposed change alone and against the combined policy in separate paired cells. Include an unchanged-policy control to estimate measurement cost. Alternate AB and BA, balancing starting order. Recheck exact restoration between visits. Schedule at least five independent paired blocks per cell for exploration. Plan ten or more for uncertainty estimates.
- **Control heat.** Run cold and thermally settled cells separately at matched ambient conditions and source limits. Specify an initial temperature window, cooldown and a settling criterion from the pilot. Record throttling throughout. An ordinary thermal limit is an outcome. If steady state cannot be reached safely, stop and retain the failed attempt.
- **Collect actual time series.** Use relative monotonic timestamps at nominal one-second intervals for resources and individual timestamps for frames, requests and inputs. Measure observation overhead. Record power in W, energy in J per completed unit where the measurement scope allows, clock sources, temperatures, throttle reasons, memory and I/O pressure, paging, queue delays and correctness. Keep wall power, component figures and battery estimates distinct.

| Cell | Fixed work and check | Primary outcomes and competing effects |
| --- | --- | --- |
| Idle and desktop | Wait 300 s after usable desktop, sample 300 s. Repeat a fixed document open, edit, save and switch sequence during background work. Verify saved content | Idle draw, memory, wakeups, time to usable document, switch delay, save latency and stalls |
| Game and input | Original offline scene with fixed quality. Warm cell uses 60 s warm-up and 120 s trace. Use #13's separate 30-click physical fixture when approved | p50/p95/p99 frame intervals, stalls, drops and 1% low. Report software latency and physical click-to-photon separately |
| Build, render and mixed load | Rebuild the same sources and render the same scene, each alone and concurrently with the game. Compare expected outputs and equal work | Completion seconds, correct units/s, energy per unit and the concurrent game's tails. Report both workloads |
| Storage | Fixed disposable dataset and operation mix with the same flush semantics. Check contents after reopening and restoring the fixture | Sustained MiB/s, request tails, foreground stalls and writeback time |
| Network and peripherals | Fixed isolated peer, packet sizes and offered load. Compare latency-oriented and bulk profiles under idle and mixed transfers, then repeat with audio, input and dock transitions | Unloaded and loaded RTT percentiles, variation, loss, useful Mbit/s, CPU, audio underruns, reconnect and wake delay |

Summarize per run, then pair by scheduled block. Publish signed Power minus Balanced deltas with native units, medians, spread and counts. Follow #13's quantile minima and missing-data rules. Use its seeded 10,000-draw paired bootstrap only for ten or more complete independent pairs with no incomplete scheduled blocks. Missing evidence stays unknown. Keep individual workload outcomes visible.

Qualify only a repeatable, meaningful benefit with supported bounds on competing regressions, correct results, stable transitions, demonstrated restoration and intact protections. Prefer the best qualified result for the declared workload. Keep the safer existing policy when evidence is inconclusive. Publish sanitized comparisons, regressions and residual limits. Send qualified game results to [#30](https://github.com/bsmokeee/ConcordNT/issues/30). Hardware tests, implementation and production approval remain outstanding.

I used Codex for this design. Google Antigravity suggested combining AC removal with a competing edit. GitHub Copilot suggested comparing thermal headroom for games and builds. I retained #13's repeated blocks. No upstream code or assets were imported.
