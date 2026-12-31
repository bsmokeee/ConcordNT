#!/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
[[ $UID == 1208 && $HOME == /home/a04 && $(ls /sys/class/net) == lo ]]
grep -qw 'concordnt.d09=1' /proc/cmdline
[[ -z ${DISPLAY-}${WAYLAND_DISPLAY-}${SWAYSOCK-}${XDG_RUNTIME_DIR-} && ! -e /dev/dri ]]
umask 077
export LC_ALL=C.UTF-8 SOURCE_DATE_EPOCH=0 TZ=UTC
cd "$HOME"
mkdir native headers desktop build browser rebuild
ln -s /usr/bin/x86_64-linux-gnu-ld.bfd native/ld
ln -s /usr/bin/x86_64-linux-gnu-as native/as
for pkg in /lab/headers/*.deb; do dpkg-deb -x "$pkg" headers; done
export D09_HEADERS="$HOME/headers" D09_FIXTURES=1
sha256sum /lab/apps/explorer/* /lab/tests/d09/*
(cd build && bash /lab/apps/explorer/build.sh)
sha256sum build/*
x86_64-linux-gnu-readelf -hW build/explorer >elf.log
grep -E 'Class:|Type:|Machine:' elf.log
grep -Eq 'Class: +ELF64' elf.log
grep -Eq 'Machine: +Advanced Micro Devices X86-64' elf.log
grep -Eq 'Type: +DYN' elf.log
mkdir -p browser/{Desktop,Downloads,Documents/Projects,Music,Videos,Pictures,Slow,Large}
touch browser/{Budget.txt,Notes.txt} browser/Documents/{Report.txt,Summary.pdf,Map.png,.hidden}
touch browser/Documents/Projects/Plan.txt browser/Slow/stale
ln -s Documents browser/Link
for ((i=0;i<4120;i++)); do : >"browser/Large/item-$i"; done
export XDG_RUNTIME_DIR="$HOME/desktop" WLR_BACKENDS=headless WLR_HEADLESS_OUTPUTS=1 WLR_RENDERER=pixman
export GDK_BACKEND=wayland GSK_RENDERER=cairo GSETTINGS_BACKEND=memory GTK_A11Y=test
export G_DEBUG=fatal-criticals
cd rebuild
cat > config <<'EOF'
xwayland disable
focus_follows_mouse no
mouse_warping none
default_border none
output HEADLESS-1 resolution 1280x720
exec echo "$WAYLAND_DISPLAY $SWAYSOCK" > "$XDG_RUNTIME_DIR/env"
EOF
sway -c "$PWD/config" >sway.log 2>&1 &
wm=$!
trap 'kill "$wm" 2>/dev/null || true' EXIT
until_ready() {
    for ((i=0;i<100;i++)); do
        if "$@"; then return; fi
        if [[ -n ${pid-} ]] && ! kill -0 "$pid" 2>/dev/null; then
            if "$@"; then return; fi
            break
        fi
        sleep .1
    done
    echo "Timeout waiting for $*"
    tail -n 12 "${log:-sway.log}"
    if [[ -n ${pid-} ]]; then swaymsg -r -t get_tree >failure.json || true; fi
    exit 1
}
until_ready test -s "$XDG_RUNTIME_DIR/env"
read -r WAYLAND_DISPLAY SWAYSOCK <"$XDG_RUNTIME_DIR/env"
export WAYLAND_DISPLAY SWAYSOCK
[[ -S $XDG_RUNTIME_DIR/$WAYLAND_DISPLAY && -S $SWAYSOCK ]]
wmcmd() { swaymsg -r "$@" | jq -e 'all(.[]; .success)' >/dev/null; }
wait_for() { until_ready grep -Fxq "KEY $1" "$log"; echo "$log $1"; }
# Keep a keyboard on the otherwise empty guest seat between wtype clients.
wtype -k Shift_L -s 540000 &
seat=$!
trap 'kill "$seat" "$wm" 2>/dev/null || true' EXIT
keys() { wtype -s 220 "$@" -s 180; }
finish() {
    until_ready grep -q '^exit us=' "$log"
    wait "$pid"
    ! kill -0 "$pid" 2>/dev/null || exit 1
    unset pid
    grep -q '^exit us=' "$log"
    if grep -Ei 'WARNING|CRITICAL|ERROR \*\*' "$log"; then exit 1; fi
}
focused() {
    swaymsg -r -t get_tree | jq -e --argjson pid "$pid" '
      .. | objects | select(.pid == $pid and .name == "Concord Explorer"
         and .shell == "xdg_shell" and .visible and .focused)
      | {name, shell, rect, focused, visible}' > "$log.window"
}
for mode in cold warm; do
    log=$mode.log
    echo "Starting $log"
    "$HOME/build/explorer" --measure "$HOME/browser" >"$log" 2>&1 &
    pid=$!
    until_ready grep -q '^first-list-paint ' "$log"
    until_ready grep -q '^settled .*rows=11 ' "$log"
    until_ready focused
    if [[ $mode == cold ]]; then
        sleep .35
        grim -l 1 cold.png
    fi
    echo "Closing $log"
    keys -M ctrl -k w -m ctrl
    finish
    cat "$log"
done

for scale in 1 1.5 2; do
    if [[ $scale != 1 ]]; then wmcmd output HEADLESS-1 resolution 1920x1080 scale "$scale"; fi
    swaymsg -r -t get_outputs | jq -e --argjson scale "$scale" 'any(.[]; .active and .scale == $scale)'
    log=ui-$scale.log
    D09_SCALE=$scale "$HOME/build/drive" --measure "$HOME/browser" >"$log" 2>&1 &
    pid=$!
    wait_for slow
    until_ready focused
    keys -M ctrl -k l -m ctrl Slow -k Return
    wait_for new-tab
    keys -M ctrl -k t -k l -m ctrl Documents -k Return
    wait_for select
    keys -k Home
    wait_for enter
    if [[ $scale == 1.5 ]]; then
        sleep .25
        grim -l 1 tabs.png
    fi
    keys -k Return
    wait_for up
    keys -M alt -k Up -m alt
    wait_for menu
    keys -M shift -k F10 -m shift
    wait_for dismiss
    keys -k Escape
    wait_for properties
    keys -M alt -k Return -m alt
    wait_for escape
    keys -k Escape
    wait_for switch
    keys -M ctrl -k Tab -m ctrl
    finish
    grep -Fxq 'D09 UI checks passed' "$log"
    grep -E '^(A11Y|PROGRESS|ERROR|D09)' "$log"
done
if grep -lxE 'concord-explore|explorer|drive' /proc/[0-9]*/comm 2>/dev/null; then exit 1; fi
echo 'D09 checks passed'
