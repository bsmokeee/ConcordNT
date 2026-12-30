# D01 · Windows and Linux windows under a Wayland compositor

For [#21](https://github.com/bsmokeee/ConcordNT/issues/21) I extended the [A05 window pair](../../docs/experiments/a05-fixtures/README.md) with synthetic input and a two-way clipboard exchange. Both clients use Xwayland on one private Sway output. The Windows path goes through stock Wine's X11 driver. The compositor handles focus, virtual input and window close. A separate Wayland reader checks the clipboard after each owner change.

## Reproduce in a disposable guest

Use a fresh [A04 Ubuntu Base amd64 environment](../../docs/experiments/a04-ubuntu-inputs/README.md) with the [B01 WineHQ package and signature checks](../../docs/experiments/b01-console-launch.md#reproduction-inputs). I used the same kernel 7.3.0-23-generic, one emulated x86-64 CPU and 12 GiB RAM. The guest had serial output only, loopback only, no host display, physical input devices, clipboard sharing or host filesystem mounts. Add `concordnt.d01=1` to the guest kernel command line. This opt-in is an accident guard. Isolation comes from the disposable VM.

1. Verify the three signed [A12 archive releases and six amd64 indexes](../../docs/experiments/a12-ubuntu-compiler-inputs.md#trust-and-signed-inputs) at the 20261228T000000Z Ubuntu snapshot. For each [additional package](ubuntu-extra.tsv), match package name, version and architecture in those indexes and fetch the listed filename from that snapshot. Check size and SHA-256 before staging as `/lab/extra/NAME.deb`. These 167 rows include all 38 B01 extras.
2. Use the same signed `resolute` release to verify `universe/source/Sources.xz` (13,374,880 bytes, SHA-256 `9c732321580ae2824f7d8cb936e12cca435a60a252d0654b8cc2a0011dc82903`). Its wlroots 0.19.2-1 row pins [the 501,332-byte source archive](https://snapshot.ubuntu.com/ubuntu/20261228T000000Z/pool/universe/w/wlroots/wlroots_0.19.2.orig.tar.bz2) to `804bd3eab10f03556628c4e977351b0b1b17bc34084342dfaff5086c54ce1fa0`. Put only `virtual-keyboard-unstable-v1.xml` and `wlr-virtual-pointer-unstable-v1.xml` from its `wlroots-0.19.2/protocol/` directory in `/lab/protocol`. The runner checks both hashes before generating bindings locally with wayland-scanner.
3. Before boot, stage the original WineHQ 11.0 package as `/lab/wine.deb`, [the base inventory](../../docs/experiments/a04-ubuntu-inputs/expected-installed.tsv) as `/lab/expected-installed.tsv` and this directory as `/lab/d01`. Keep inputs read-only for UID 1208. Boot offline with the A04 mounts, empty apt sources and an empty, writable home for the unprivileged build user. Check the base inventory before adding packages. Run the following inside the guest as root for package setup, then drop privileges for the complete fixture.

```bash
set -euo pipefail
export LC_ALL=C DEBIAN_FRONTEND=noninteractive
cd /lab
touch empty.list
mkdir -p empty /tmp/.X11-unix
chmod 1777 /tmp/.X11-unix
apt-get --no-remove --no-install-recommends -o Dir::Etc::sourcelist=/lab/empty.list \
    -o Dir::Etc::sourceparts=/lab/empty -y install /lab/extra/*.deb
dpkg --audit > audit
test ! -s audit
dpkg-query -W -f='${db:Status-Status}\t${Package}\t${Version}\t${Architecture}\n' |
    awk -F '\t' 'BEGIN {OFS="\t"} $1=="installed" {print $2,$3,$4}' |
    sort -t $'\t' -k1,1 > installed
sort -t $'\t' -k1,1 expected-installed.tsv d01/ubuntu-extra.tsv | cmp - installed
setpriv --reuid=1208 --regid=1208 --clear-groups --no-new-privs \
    env -i PATH=/usr/bin:/bin LC_ALL=C TZ=UTC HOME=/home/a04 SOURCE_DATE_EPOCH=0 \
    timeout -k 5 300 /bin/bash /lab/d01/run.sh
```

The [runner](run.sh) builds both clients twice and requires byte equality. It starts its own compositor and Wine prefix. Run only with disposable state. The clients replace clipboard contents and the runner sends virtual keys and clicks to the guest seat. No personal session, external content or saved clipboard is needed.

## Checks

The [seat helper](seat.c) requests one virtual keyboard and one virtual pointer on the guest compositor's single seat. Each line from the runner advances a fixed script. The helper cannot choose an arbitrary key sequence. The windows float in known positions on one 1280×800 headless output. Each click has a cross-window move and a second motion within the target before button press. The runner checks the Xwayland process and socket, two distinct Sway container IDs, the visible focused node at each handoff and the Wine driver's presence in the PE process.

| Compositor focus | Synthetic input | Required receiver evidence |
| --- | --- | --- |
| [Linux Xlib](linux.c) | Left click and F1 | One button press. Own the X11 clipboard and offer the first random token. The Wayland reader gets exactly those bytes. |
| [Windows PE32+](windows.c) | Left click, F1 and F2 | One client click. Read the first token via CF_UNICODETEXT, then replace it with a distinct second token. |
| Linux Xlib again | F2 | Lose ownership. The Wayland reader gets the second token. Read it independently via UTF8_STRING from a different X owner. |
| Close Windows, then Linux | Sway close requests | Each loop receives close and destroy, exits with zero and disappears from the compositor tree. |

Extra or missing test events fail the exact transcript comparison. Focus event counts can vary, so the runner checks loss and regain and requires focus during each key and button event. Window activation alone cannot pass. Neither can a same-client clipboard echo.

## Guest evidence

The 122 base rows and 289 final rows matched, both dpkg audits were empty and the final installed TSV SHA-256 was `c59cc5b81e922f99b1592fd163793cc2025030ecc6bceacd8e10710242573722`. I checked each archive digest and size, then used the guest's offline apt resolution and installed versions to verify the complete package set. This covers the listed packages. Wine itself runs from the extracted B01 package with only the dependencies needed in this lab.

I observed the following output on 2026-12-30 UTC. Each vertical bar separates log lines. IDs and transient focus counts are run-specific. Wine's CRT line endings are normalized for comparison.

```text
SHA-256  a/linux        a79d366db0320dd2d442152aaac11e0b6f9f50e48ead0b4152c06ba8da184e5f
SHA-256  a/seat         6a3358736c78ceef4f31466ad538bb4e410191dc1307883a9158fce3a2d7179b
SHA-256  a/windows.exe  bd857f7e8b61530f06d74acd193b6b54a724a34adba974ca0df9792413319586
focused  Linux 6/4194305 | Windows 7/16777217 | Linux 6/4194305
linux    shown | in | out | in | click | F1 sent | out | in | out | in | lost | F2 read | close | out | destroy
windows  in | shown winex11 | out | in | click | F1 read | F2 sent | out | in | close | out | destroy
D01_PASS
guest exit 0
```

Earlier probes exposed two issues. A compositor cursor command alone produced no Linux click. The first virtual-seat version received the Linux click but missed the Windows click. A single cross-window move also left the reported pointer outside the Windows client. I added an in-window motion, used fixed floating geometry and checked both button events. I also separated the clipboard writes and waited for the ownership transition. The supplied spacing is part of the test. Rapid clipboard replacement and arbitrary layouts remain open. During teardown the compositor can close IPC before acknowledging the exit command. I require its actual exit status.

## Scope and sources

I used the following existing interfaces without patching or vendoring them.

- [Wine 11.0 window management](https://github.com/wine-mirror/wine/blob/wine-11.0/dlls/winex11.drv/window.c) and [clipboard driver](https://github.com/wine-mirror/wine/blob/wine-11.0/dlls/winex11.drv/clipboard.c), LGPL-2.1-or-later. [GetMessageW](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getmessagew) has a separate error exit.
- [Sway 1.11 IPC](https://github.com/swaywm/sway/blob/1.11/sway/sway-ipc.7.scd) and [compositor controls](https://github.com/swaywm/sway/blob/1.11/sway/sway.5.scd), MIT. [Xwayland 24.1.10](https://gitlab.freedesktop.org/xorg/xserver/-/tree/xwayland-24.1.10/hw/xwayland) and [Xlib](https://www.x.org/releases/current/doc/libX11/libX11/libX11.html) use X.Org permissive terms with component notices in the packages.
- [Virtual keyboard](https://wayland.app/protocols/virtual-keyboard-unstable-v1) and [virtual pointer](https://wayland.app/protocols/wlr-virtual-pointer-unstable-v1) descriptions, MIT terms in the two pinned XML files. [wl-paste](https://github.com/bugaevc/wl-clipboard/tree/v2.2.1/src) 2.2.1 is a separate GPL-3.0-or-later program.

The D01 row set covers a synthetic headless seat, X11 clients under Wayland, ordinary foreground input and ASCII tokens through Unicode text APIs. Native Wayland Wine, a real Windows reference for the extended pair, rendering quality, physical input or latency, other keyboard layouts and clipboard formats, accessibility, shell fidelity, cross-app isolation and desktop permission policy are unmeasured. I left [GUI-01 through GUI-04](../../docs/compatibility/compatibility-matrix.json) unpromoted. No personal desktop or production permission changes are involved.
