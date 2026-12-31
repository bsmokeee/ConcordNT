#!/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
[[ $UID == 1208 && $HOME == /home/a04 && $(ls /sys/class/net) == lo ]]
grep -qw 'concordnt.d11=1' /proc/cmdline
[[ -z ${DISPLAY-}${WAYLAND_DISPLAY-}${SWAYSOCK-}${XDG_RUNTIME_DIR-} && ! -e /dev/dri ]]
umask 077
export LC_ALL=C.UTF-8 SOURCE_DATE_EPOCH=0 TZ=UTC
cd "$HOME"
sha256sum /lab/tests/d11/*
# Build with the same pinned headers, rerun D09 and leave its evidence intact.
D11_FIXTURES=1 bash /lab/tests/d09/run.sh
[[ ! -e d11-fixtures ]]
"$HOME/build/search-check" | tee rebuild/reader.log
grep -Fxq 'D11 reader passed' rebuild/reader.log

export XDG_RUNTIME_DIR="$HOME/search-runtime" WLR_BACKENDS=headless WLR_HEADLESS_OUTPUTS=1 WLR_RENDERER=pixman
export GDK_BACKEND=wayland GSK_RENDERER=cairo GSETTINGS_BACKEND=memory GTK_A11Y=test G_DEBUG=fatal-criticals
mkdir "$XDG_RUNTIME_DIR"
cd rebuild
sway -c "$PWD/config" >search-sway.log 2>&1 &
wm=$!
trap 'kill "$wm" 2>/dev/null || true' EXIT
for ((i=0;i<100;i++)); do
    if [[ -s $XDG_RUNTIME_DIR/env ]]; then break; fi
    sleep .1
done
read -r WAYLAND_DISPLAY SWAYSOCK <"$XDG_RUNTIME_DIR/env"
export WAYLAND_DISPLAY SWAYSOCK
[[ -S $XDG_RUNTIME_DIR/$WAYLAND_DISPLAY && -S $SWAYSOCK ]]
wtype -k Shift_L -s 240000 &
seat=$!
trap 'kill "$seat" "$wm" 2>/dev/null || true' EXIT
"$HOME/build/search-ui" --measure "$HOME/d11-fixtures" >search.log 2>&1 &
pid=$!
await_change() {
    for ((i=0;i<140;i++)); do
        if grep -Fxq "CHANGE $1" search.log; then return; fi
        if ! kill -0 "$pid" 2>/dev/null; then break; fi
        sleep .15
    done
    tail -n 10 search.log
    exit 1
}
dir="$HOME/d11-fixtures/Names10000"
await_change create
( set -C; printf abc >"$dir/new-item" )
await_change append
printf def >>"$dir/new-item"
await_change rename
mv -T "$dir/new-item" "$dir/renamed"
await_change delete
unlink "$dir/renamed"
await_change deny
chmod 000 "$dir"
await_change restore
chmod 700 "$dir"
wtype -s 220 -k F5 -s 180
for ((i=0;i<140;i++)); do
    if ! kill -0 "$pid" 2>/dev/null; then break; fi
    sleep .15
done
if kill -0 "$pid" 2>/dev/null; then
    tail -n 10 search.log
    exit 1
fi
wait "$pid"
grep -q '^exit us=' search.log
grep -Fxq 'PASS UI permission withdrawal, F5 recheck and opt-out' search.log
if grep -Ei 'WARNING|CRITICAL|ERROR \*\*' search.log; then exit 1; fi
grep '^PASS UI' search.log
if grep -lxE 'concord-explore|search-check|search-ui' /proc/[0-9]*/comm 2>/dev/null; then exit 1; fi
echo 'D11 checks passed'
