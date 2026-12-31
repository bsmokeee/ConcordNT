# D19 · Returning to a private desktop

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/84#issuecomment-8246389035) · [Lab task](https://github.com/bsmokeee/ConcordNT/issues/84) · [Security design](SECURITY-DESIGN.md)

**Readiness decision** — Keep the existing window guest as a control. Use a separate, disposable distribution desktop for the two-user trial. A running editor must retain its draft while its owner is away. The second user must get a private desktop. A fresh editor that reopens a saved file cannot establish either result.

## What the current lab establishes

| Existing evidence | Limit for this decision |
|---|---|
| [B03](../tests/b03/README.md) verified private app directories and denied peer reads and writes for two standard accounts. The separate Wine run used one account. | A prefix separates configuration. Desktop visibility and input routing need their own checks. |
| [D01](../tests/d01/README.md) transferred clipboard text between Xwayland clients on one private Sway output. | This is a useful same-user control. Its headless session cannot show the distribution greeter switching users. |
| [D04](../tests/d04/README.md) retained Run choices and returned keyboard focus in a private display. | Two console PE launches reported a missing runtime directory variable. They establish no graphical sign-in or history isolation. |

I checked the first tab-separated field in the [122 base rows](experiments/a04-ubuntu-inputs/expected-installed.tsv) and [167 D01 additions](../tests/d01/ubuntu-extra.tsv). Together they list `login`, `libsystemd0`, `seatd`, `sway` and `xwayland`. Neither list contains `systemd`, `libpam-systemd`, `gdm3`, `gnome-shell` or `swaylock`. This checks the recorded inputs only. A client library or a seat manager cannot establish that the required login and lock services ran.

## Provider and trust boundary

For the first reference run, use a supported Ubuntu Desktop 26.04 LTS amd64 guest with the distribution's GDM, GNOME Shell, Wayland and logind. The [Ubuntu GDM plan](https://ubuntu.com/project/docs/maintainers/test-plans/desktop-team/GDM/) includes switching to another user and unlocking the previous session. [GNOME's session guide](https://help.gnome.org/gnome-help/shell-exit.html) distinguishes switching from logging out. [Lock-screen notification policy](https://help.gnome.org/gnome-help/shell-notifications.html) can expose previews. Record the default separately from any approved restrictive policy. Never count a later restricted run as a pass for the default.

The native greeter and locker own authentication, including errors and recovery. The native desktop owns the seat, focus, clipboard, accessibility and notifications. The compatibility runtime, apps, launcher and Control Panel must never collect credentials, imitate a trusted prompt or decide that a user has unlocked. Keep app state scoped to each OS account. Compare the provider's normal session and active-seat indications locally with the visible result. [login1 version 259](https://www.freedesktop.org/software/systemd/man/259/org.freedesktop.login1.html) documents a reported `LockedHint`. A hint alone cannot establish privacy. Check the matching manual for the actual installed version.

## Conditions for a future run

1. Use a verified disposable image with one virtual seat, no shared host directories, clipboard, account sync, network or personal data. Record image source and digest, exact component and app versions, session type, lock and notification policies, standard-user permissions, accessibility settings, locale, scale and input mode. Missing provider support blocks that case. Do not weaken policy to obtain it.
2. Use two unrelated disposable standard accounts A and B. In each account use original benign native and Windows-compatible fixtures with the same app names and filenames. Give each a different equal-length synthetic document, unsaved edit, caret position, recent choice, clipboard value, notification and app setting. Use only supported desktop interfaces. Keep any authentication interaction with the authorized operator and the native UI.
3. For each surface, first establish the owner can see its marker. Check both directions. Use positive controls again after a switch, refreshing transient content in the owner's own session as needed. Check clipboard visibility in an empty scratch field. A cleared clipboard may be valid under the recorded policy. For notifications, confirm the same source delivers on the unlocked desktop, then check a separate event during lock. Missing controls mean **inconclusive**. Any peer exposure, including a brief preview or spoken label, means **fail**.

## Scenario record

All rows are **unrun**. Record the provider baseline and ConcordNT integration independently. Repeat the switch in reverse. For each row record the observed state, owner control, peer exposure, keyboard and accessibility results, verdict and cleanup outcome. Use separate outcomes for unavailable features and missing evidence.

| Step | Required observation |
|---|---|
| Sign in and prepare | Each user reaches their own desktop and sees only their own recent items and settings. Leave A's editor focused with a draft. Record the expected document and caret locally. |
| Lock and rejected unlock | The supported rejection case leaves the session locked with no editor input or draft exposure. Check chooser, notification preview, keyboard focus and spoken feedback. No session ends. |
| Switch to B | A remains signed in and protected. Check B's desktop, task switcher, window previews, launcher, recent documents, clipboard, notifications and both app profiles before replacing any contents. Establish B's own controls and leave a distinct draft. |
| Return to A | Require the provider's normal reauthentication. Confirm the original session, both documents' saved and unsaved portions in A's apps, caret, focus and private settings. B's draft and notifications stay private. Repeat with B as returning owner. |
| Cancel sign-out | With edits pending, target initial focus on **Cancel**. Test Enter on Cancel and Escape separately. Verify both edits survive, focus returns to the edited field and the owner can continue typing. Verify the peer's draft independently on return. Record any missing prompt or different focus behavior. |
| Complete sign-out | Save intentionally and sign out. Confirm the old graphical session ended and cannot be resumed as locked. Check the peer still has their own work. On a new sign-in distinguish deliberate file restoration from the original live session. |

Use [keyboard navigation](https://help.gnome.org/gnome-help/keyboard-nav.html) throughout. Record reverse traversal, visible focus, high contrast, accessible names, announcements and error recovery separately. Compare the native provider baseline with [#27](https://github.com/bsmokeee/ConcordNT/issues/27) launcher and [#41](https://github.com/bsmokeee/ConcordNT/issues/41) classic account settings only when integrated. Track [#88](https://github.com/bsmokeee/ConcordNT/issues/88) W02.01–03 under [#83](https://github.com/bsmokeee/ConcordNT/issues/83). Use the Windows 10 reference except for Windows 11 Start and centered taskbar. Preserve native trust indicators and original or licensed assets. Account administration, alternative providers and visual fidelity remain untested.

## Stop and cleanup

On ambiguous ownership, exposure or unavailable locking, stop the transition and keep the guest private. Use only the provider's normal recovery UI. If safe return is unavailable, discard the guest and repeat from a clean image after review. Preserve no session snapshots. End both disposable sessions when possible and discard the guest, overlays and temporary evidence. Publish only the sanitized table and environment facts. Omit account and session identifiers, document contents, keys, raw logs, screenshots and audio. Report security concerns through the [private process](../SECURITY.md).

This proposal authorizes no changes or authentication trials. Existing authentication and human security review requirements stand. Production requires independent human security review and explicit owner approval. I used Codex for the analysis, Google Antigravity for keyboard cancellation and GitHub Copilot for paired visibility controls.
