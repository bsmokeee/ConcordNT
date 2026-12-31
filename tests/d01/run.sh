#!/bin/bash
# SPDX-License-Identifier: MIT
# Run as the unprivileged build user in a fresh offline guest only.
set -euo pipefail
[[ $UID == 1208 && $HOME == /home/a04 && $(ls /sys/class/net) == lo ]]
grep -qw 'concordnt.d01=1' /proc/cmdline
[[ -z ${DISPLAY-}${WAYLAND_DISPLAY-}${SWAYSOCK-}${XDG_RUNTIME_DIR-} ]]
umask 077
export LC_ALL=C.UTF-8 SOURCE_DATE_EPOCH=0 TZ=UTC
src=$(cd "$(dirname "$0")" && pwd)
cd "$HOME"
mkdir rebuild native stock desktop protocols
ln -s /usr/bin/x86_64-linux-gnu-ld.bfd native/ld
ln -s /usr/bin/x86_64-linux-gnu-as native/as
common=(-std=c17 -O2 -Wall -Wextra -Werror)
(cd /lab/protocol
 sha256sum -c <<'EOF'
7ad7870003ecd592cae47dc19d277a609b7f18fd7b7be012623cf3225a7294f5  virtual-keyboard-unstable-v1.xml
3ff6d540be0bc5228195bf072bde42117ea17945a5c2061add5d3cf97d6bb524  wlr-virtual-pointer-unstable-v1.xml
EOF
 for part in keyboard pointer; do
    xml=(*virtual-"$part"-unstable-v1.xml)
    wayland-scanner client-header "$xml" "$HOME/protocols/$part.h"
    wayland-scanner private-code "$xml" "$HOME/protocols/$part.c"
 done)
seat_flags=()
if grep -Fxq 'concordnt.switch=1' < <(tr ' ' '\n' </proc/cmdline); then
    grep -Fxq 'concordnt.d04=1' < <(tr ' ' '\n' </proc/cmdline)
    seat_flags=(-DD04_SWITCH)
    sha256sum /lab/d04/switch/{workflow,flip}.sh > rebuild/switch.sha
fi
for dir in a b; do
    mkdir "$dir"
    x86_64-linux-gnu-gcc-15 -B"$HOME/native/" "${common[@]}" -fPIE -pie \
        "$src/linux.c" -o "$dir/linux" -lX11
    x86_64-linux-gnu-gcc-15 -B"$HOME/native/" "${common[@]}" -fPIE -pie \
        "${seat_flags[@]}" -Iprotocols "$src/seat.c" protocols/*.c -o "$dir/seat" -lwayland-client -lxkbcommon
    x86_64-w64-mingw32-gcc-posix "${common[@]}" -municode -Wl,--no-insert-timestamp \
        "$src/windows.c" -o "$dir/windows.exe" -luser32
done
for name in linux windows.exe seat; do cmp "a/$name" "b/$name"; done
sha256sum "$src"/*.c "$src/run.sh" a/* > rebuild/build.sha
echo '3ea2463584eb0891f3e1230c3d1d71d09c9f3a03f696d46d98d79bce17808194  /lab/wine.deb' | sha256sum -c -
dpkg-deb -x /lab/wine.deb stock
export PATH="$HOME/stock/opt/wine-stable/bin:$PATH" WINEPREFIX="$HOME/prefix"
export WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml=' XDG_RUNTIME_DIR="$HOME/desktop"
export WLR_BACKENDS=headless WLR_HEADLESS_OUTPUTS=1 WLR_RENDERER=pixman
cd rebuild
cat > config <<'EOF'
xwayland force
focus_follows_mouse no
mouse_warping none
output HEADLESS-1 resolution 1280x800
for_window [title="^D01-Linux$"] floating enable, move position 100 40
for_window [title="^D01-Windows$"] floating enable, move position 740 40
exec echo "$DISPLAY $WAYLAND_DISPLAY $SWAYSOCK" > "$XDG_RUNTIME_DIR/env"
EOF
sway -c "$PWD/config" > sway.log 2>&1 &
wm=$!
trap 'kill "$wm" 2>/dev/null || true' EXIT

until_ready() {
    local i
    for ((i=0; i<100; i++)); do
        if "$@"; then return; fi
        sleep .1
    done
    echo "Timeout waiting for $*" >&2
    exit 1
}
until_ready test -s "$XDG_RUNTIME_DIR/env"
read -r DISPLAY WAYLAND_DISPLAY SWAYSOCK < "$XDG_RUNTIME_DIR/env"
export DISPLAY WAYLAND_DISPLAY SWAYSOCK
[[ $DISPLAY == :[0-9]* && -S /tmp/.X11-unix/X${DISPLAY#:} &&
   -S $XDG_RUNTIME_DIR/$WAYLAND_DISPLAY && -S $SWAYSOCK ]]
swaymsg -r -t get_outputs | jq -e 'map(select(.active) | .name) == ["HEADLESS-1"]'
grep -lx Xwayland /proc/[0-9]*/comm > server
[[ $(wc -l <server) == 1 ]]
coproc SEAT { ../a/seat; }
seat_pid=$SEAT_PID
ready() {
    local ack
    read -r -t 10 ack <&"${SEAT[0]}"
    [[ $ack == ready ]]
}
advance() {
    echo >&"${SEAT[1]}"
    ready
}
ready
wine --version
timeout -k 5 150 wine wineboot -i > boot.log 2>&1
timeout -k 5 45 wineserver -w
a="native-$(cat /proc/sys/kernel/random/uuid)"
b="win32-$(cat /proc/sys/kernel/random/uuid)"
printf %s "$a" > from-linux
printf %s "$b" > from-windows

# Select a unique mapped Xwayland node. Use the same container for all actions.
find_node() {
    swaymsg -r -t get_tree | jq -er --arg name "D01-$1" '
        [.. | objects | select(.name == $name and .shell == "xwayland" and .window > 0)]
        | select(length == 1) | .[0].id' > "$1.id"
}
focused() {
    swaymsg -r -t get_tree | jq -ec --argjson id "$1" '
        .. | objects | select(.id == $id and .focused and .visible and .shell == "xwayland")
        | {id,name,window,pid,rect,shell,focused}' > current
}
focus() {
    swaymsg -q "[con_id=$1] focus"
    until_ready focused "$1"
    cat current >> focus.log
}
click() {
    advance
    until_ready grep -q '^click' "$1"
}
key() {
    advance
    until_ready grep -q "^$1 $2" "$3"
}
paste() {
    timeout 6 wl-paste --no-newline > wayland && cmp -s "$1" wayland
}

../a/linux "$a" "$b" > linux.log &
native=$!
until_ready find_node Linux
lin=$(<Linux.id)
wine ../a/windows.exe "$a" "$b" > windows.raw 2>wine.log &
pe=$!
until_ready find_node Windows
win=$(<Windows.id)
[[ $lin != "$win" ]]
# Wine's CRT redirects stdout using CRLF.
win_log() { tr -d '\r' < windows.raw > windows.log; grep -Fxq "$1" windows.log; }
until_ready win_log 'shown winex11'
focus "$lin"
until_ready win_log out
expected_click=(click)
if (( ${#seat_flags[@]} )); then
    expected_click=()
    source /lab/d04/switch/workflow.sh
else
    click linux.log
    key F1 sent linux.log
    until_ready paste from-linux
    focus "$win"
    until_ready grep -Fxq out linux.log
    click windows.raw
    key F1 read windows.raw
    # Keep the two ownership changes apart. SelectionClear and both peers check the transfer.
    sleep .7
    key F2 sent windows.raw
    focus "$lin"
    until_ready grep -Fxq lost linux.log
    until_ready paste from-windows
    key F2 read linux.log
    swaymsg -q "[con_id=$win] kill"
    wait "$pe"
fi
swaymsg -q "[con_id=$lin] kill"
wait "$native"
tr -d '\r' < windows.raw > windows.log
swaymsg -r -t get_tree | jq -e --argjson a "$lin" --argjson b "$win" '
    [.. | objects | select(.id == $a or .id == $b)] == []'
for f in linux.log windows.log; do
    awk '$1=="in" {focused=1; gained++}
         $1=="out" {focused=0; lost++}
         /^(F[12]|click)/ && !focused {bad=1}
         END {exit bad || gained<2 || !lost}' "$f"
done
diff -u <(printf '%s\n' shown "${expected_click[@]}" 'F1 sent' lost 'F2 read' close destroy) \
        <(grep -Ev '^(in|out)$' linux.log)
diff -u <(printf '%s\n' 'shown winex11' "${expected_click[@]}" 'F1 read' 'F2 sent' close destroy) \
        <(grep -Ev '^(in|out)$' windows.log)
timeout -k 5 45 wineserver -w
echo >&"${SEAT[1]}"
wait "$seat_pid"
# The exit command can close IPC before its reply. Require the actual process to exit cleanly.
swaymsg -q exit || echo "Checking compositor exit directly" >&2
wait "$wm"
trap - EXIT
if (( ${#seat_flags[@]} )); then
    echo D04_SWITCH_PASS
else
    echo D01_PASS
fi
