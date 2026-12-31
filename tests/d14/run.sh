#!/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
[[ $UID == 1208 && $HOME == /home/a04 && $(ls /sys/class/net) == lo ]]
grep -qw 'concordnt.d14=1' /proc/cmdline
[[ -z ${DISPLAY-}${WAYLAND_DISPLAY-}${SWAYSOCK-}${XDG_RUNTIME_DIR-}${DBUS_SESSION_BUS_ADDRESS-} && ! -e /dev/dri ]]
grep -Eq '^NoNewPrivs:[[:space:]]+1$' /proc/self/status
grep -Eq '^CapEff:[[:space:]]+0+$' /proc/self/status
umask 077
export LC_ALL=C.UTF-8 SOURCE_DATE_EPOCH=0 TZ=UTC
cd "$HOME"
sha256sum /lab/{prior,apps/explorer,tests/d14}/*
mkdir native headers rebuild session browser browser/{Work,Denied}
ln -s /usr/bin/x86_64-linux-gnu-ld.bfd native/ld
ln -s /usr/bin/x86_64-linux-gnu-as native/as
for pkg in /lab/headers/*.deb; do dpkg-deb -x "$pkg" headers; done
export D09_HEADERS="$HOME/headers"
touch "browser/Work/Local Ω.txt" browser/Work/Preview.png browser/Denied/private
ln -s Work browser/Link
chmod 000 browser/Denied
[[ ! -r browser/Denied/private && ! -w /lab/apps/explorer/main.c ]]
sha256sum browser/Work/* >browser.sha256
cd rebuild
bash /lab/tests/d14/packages.sh
exe="$HOME/slot-13/concord-explorer"
x86_64-linux-gnu-readelf -dW "$exe" | awk '/NEEDED/ {print $NF}' | sort >deps
printf '[%s]\n' libc.so.6 libcairo.so.2 libgio-2.0.so.0 libglib-2.0.so.0 libgobject-2.0.so.0 libgtk-4.so.1 >allow
cat deps
cmp deps allow

export XDG_RUNTIME_DIR="$HOME/session" WLR_BACKENDS=headless WLR_HEADLESS_OUTPUTS=1 WLR_RENDERER=pixman
export GDK_BACKEND=wayland GSK_RENDERER=cairo GSETTINGS_BACKEND=memory GTK_A11Y=test G_DEBUG=fatal-criticals
cat >config <<'EOF'
xwayland disable
focus_follows_mouse no
mouse_warping none
output HEADLESS-1 resolution 1280x720
exec echo "$WAYLAND_DISPLAY $SWAYSOCK" > "$XDG_RUNTIME_DIR/env"
EOF
dbus-daemon --session --fork --print-address=1 --print-pid=3 >bus.address 3>bus.pid
read -r DBUS_SESSION_BUS_ADDRESS <bus.address
export DBUS_SESSION_BUS_ADDRESS
read -r bus <bus.pid
sway -c "$PWD/config" >sway.log 2>&1 &
wm=$!
trap 'kill "$wm" "$bus" 2>/dev/null || true' EXIT
ready() {
    for ((i=0;i<140;i++)); do
        if "$@"; then return; fi
        sleep .1
    done
    echo "Not ready: $*"
    exit 1
}
ready test -s "$XDG_RUNTIME_DIR/env"
read -r WAYLAND_DISPLAY SWAYSOCK <"$XDG_RUNTIME_DIR/env"
export WAYLAND_DISPLAY SWAYSOCK
[[ -S $XDG_RUNTIME_DIR/$WAYLAND_DISPLAY && -S $SWAYSOCK ]]
wtype -k Shift_L -s 300000 &
seat=$!
trap 'kill "$seat" "$wm" "$bus" 2>/dev/null || true' EXIT
trace=(strace -f -qq -e trace=%network,execve,execveat,clone,clone3,openat,io_uring_setup)
"${trace[@]}" -o baseline.trace /usr/bin/true
grep -q 'execve(' baseline.trace
if grep -Eq 'socket\(|connect\(' baseline.trace; then exit 1; fi
echo 'PASS local tracer control'
window() {
    swaymsg -r -t get_tree | jq -e '.. | objects | select(.focused and .visible and .name=="Concord Explorer") | .pid' >pid
}
start() {
    mode=$1
    shift
    "${trace[@]}" -o "$mode.trace" -- "$@" >"$mode.log" 2>&1 &
    tracer=$!
    ready window
    read -r pid <pid
    [[ $(readlink "/proc/$pid/exe") == "$(readlink -f "$1")" ]]
    grep -Eq '^CapEff:[[:space:]]+0+$' "/proc/$pid/status"
    grep -Eq '^NoNewPrivs:[[:space:]]+1$' "/proc/$pid/status"
}
idle() {
    local count
    count=$(awk '/^Threads:/ {print $2}' "/proc/$pid/status")
    (( count >= 1 && count <= 32 ))
    [[ -z $(cat /proc/"$pid"/task/*/children) ]]
    echo "IDLE $mode one Explorer process, zero children, $count threads"
}
finish() {
    wtype -s 300 -M ctrl -k w -m ctrl
    wait "$tracer"
    [[ ! -e /proc/$pid && $(grep -Ec 'execve(at)?\(' "$mode.trace") == 1 ]]
    grep -q 'connect(.*AF_UNIX' "$mode.trace"
    # Look at attempts, even if no connection could have succeeded.
    if grep -E 'AF_INET|AF_PACKET|AF_VSOCK|io_uring_setup\(' "$mode.trace"; then exit 1; fi
    if grep -E 'WARNING|CRITICAL|ERROR \*\*' "$mode.log"; then exit 1; fi
    echo "PASS $mode local IPC observed, no Internet sockets or helper exec, closed"
}
start restored "$HOME/current/concord-explorer" --desktop "$HOME/browser/Work"
ready grep -q 'openat(.*"Work".*O_DIRECTORY' restored.trace
finish
start default "$exe" --desktop "$HOME/browser/Work"
ready grep -q 'openat(.*"Work".*O_DIRECTORY' default.trace
idle
sleep 32
idle
finish

start manager "$exe" --file-manager "$HOME/browser"
uri=file:///home/a04/browser
service=org.freedesktop.FileManager1
call() {
    dbus-send --session --dest="$service" --print-reply --reply-timeout=16000 \
        /org/freedesktop/FileManager1 "$service.$1" "array:string:$2" string: >reply 2>&1
}
refuse() {
    if call ShowFolders "$1"; then exit 1; fi
    grep -q 'Cannot show this location' reply
}
call ShowFolders "$uri/Work"
call ShowItems "$uri/Work/Local%20%CE%A9.txt"
refuse 'smb://example.invalid/documents'
refuse 'file://example.invalid/home/a04/browser/Work'
refuse 'file:///home/a04'
refuse "$uri/Link"
refuse "$uri/Denied"
grep -q 'openat(.*"Denied".*EACCES' manager.trace
call ShowFolders "$uri/Work"
echo 'PASS reveal, remote and out-of-scope refusal, link refusal, ordinary permission denial and recovery'
idle
finish
(cd "$HOME" && sha256sum -c browser.sha256)
echo 'D14 checks passed'
