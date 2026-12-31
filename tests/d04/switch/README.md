# D04 · Alt+Tab between two guest applications

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8248346451) · [D04](https://github.com/bsmokeee/ConcordNT/issues/27) · [D01 baseline](../../d01/README.md)

I compared the same Linux Xlib and Windows PE clients under Sway 1.11 with Xwayland and Wine 11.0. In D01 the driver explicitly focuses each window and clicks both clients. In the opt-in D04 run it focuses Linux once. The [private seat](../../d01/seat.c) then supplies only keys. Both clients need to lose and regain focus and handle the correct keys.

## Reproduce

1. Follow the [D01 guest recipe](../../d01/README.md#reproduce-in-a-disposable-guest) with its A04 and B01 inputs, detached display, no external network or input and no host shares. Use the [current runner](../../d01/run.sh) and original clients. Use a fresh guest for each arm. Never run the seat on a personal desktop.
2. For the control use only `concordnt.d01=1`. For the switch case append `concordnt.d04=1 concordnt.switch=1` and stage [workflow.sh](workflow.sh) and [flip.sh](flip.sh) read-only in `/lab/d04/switch/`. In both arms run `timeout -k 5 300 /bin/bash /lab/d01/run.sh` after the D01 isolation and privilege drop. Each arm builds each binary twice and requires equality.
3. Require `D01_PASS` and `D04_SWITCH_PASS` respectively, clean guest exits, package inventories, signature, source hashes and transcript checks. The scripts leave the logs under `/home/a04/rebuild/` inside the guest. Retain only the test evidence and discard both guests.

## Checks

| Action | Required outcome |
| --- | --- |
| F1 in Linux | Xlib owns the first synthetic token. A separate Wayland reader matches it. |
| Alt+Tab | The original Linux client reports focus loss. The original Windows client reports focus gain. The compositor reports the Windows container focused and visible. |
| F1 and F2 in Windows | The Win32 message loop reads the first token and publishes the second. |
| Alt+Tab and F2 | Both focus events reverse. The Wayland reader and the original Linux client receive the second token. |
| Close Windows and press Alt+Tab again | After the peer leaves the tree the binding reports `alone`. Linux retains focus. Closing it removes the last test window. |

The exact client transcripts reject extra F1/F2 actions or clicks. The [workflow](workflow.sh) checks new focus events after each handoff begins. The switch uses Sway’s private Mod1+Tab binding with key repeat disabled. The [binding handler](flip.sh) compares the two recorded container IDs, X window IDs and reported PIDs against a fresh tree snapshot before targeting the other visible peer by numeric container ID. A solitary original peer takes no action. The runner holds the fixtures stable during each switch.

## Comparison and limits

[Guest observations](observed.txt) show the same focus order, clipboard transfers, closes and binary hashes for both clients. The D01 seat still builds to the previously recorded digest. The D04 binding switched to Windows, returned to Linux without a pointer event and ignored the retired peer. The exact transient focus sequences differ. The logs show software rendering fallback, keymap warnings and Xwayland window/property diagnostics. In both runs the compositor closed IPC before the final exit reply. Its process returned zero.

The two original fixtures share a trusted, private synthetic session. Initial discovery uses their titles. Neither titles, PIDs, app-writable records nor the snapshot before a separate focus request authenticate an app. Concurrent replacement, additional clients, arbitrary programs and hostile session peers are outside this test.

[W03.06](https://github.com/bsmokeee/ConcordNT/issues/88) targets [Windows 10 desktop behavior](https://github.com/bsmokeee/ConcordNT/issues/83). This checks the two-window keyboard path with a US keymap. Switcher visuals, cycling through more windows, key hold, installed-app integration, games, native Wayland clients, scaling, assistive technology and physical timing remain open. No host hotkeys, compatibility promotions or production changes.

I used the existing [D01 inputs and licenses](../../d01/README.md#scope-and-sources), including Sway 1.11 [binding and focus commands](https://github.com/swaywm/sway/blob/1.11/sway/sway.5.scd), [focus behavior](https://github.com/swaywm/sway/blob/1.11/sway/commands/focus.c) and [IPC](https://github.com/swaywm/sway/blob/1.11/sway/sway-ipc.7.scd) under MIT. I chose an explicit pair because directional focus depends on geometry. No upstream source was imported.
