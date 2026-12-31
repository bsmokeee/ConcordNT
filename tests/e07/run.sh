#!/bin/bash
# SPDX-License-Identifier: MIT
# Fresh E07 lab VM only. The compositor and all its outputs are private.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C TZ=UTC
[[ $UID == 1208 && $HOME == /home/a04 && $(ls /sys/class/net) == lo ]]
[[ ${E07_GUEST-} == isolated && ! -e /dev/dri && ! -e /dev/snd ]]
[[ -z ${DISPLAY-}${WAYLAND_DISPLAY-}${SWAYSOCK-}${XDG_RUNTIME_DIR-} ]]
src=$(cd "$(dirname "$0")" && pwd)
cd "$HOME"
echo '3ea2463584eb0891f3e1230c3d1d71d09c9f3a03f696d46d98d79bce17808194  /lab/wine.deb' | sha256sum -c -
mkdir e07 stock
dpkg-deb -x /lab/wine.deb stock
bin="$HOME/stock/opt/wine-stable/bin"
(
    cd "$bin"
    sha256sum -c <<'PINS'
0f3a7085de3c80201caa35015d70304f88872727e709002b2f73b5537b796c7b  wine
5cd165352a18c7992b10bcf66aa5a0df8d6f00dbe03271f03d4f56dbd84d5673  wineserver
PINS
)
cd e07
mkdir prefix runtime
export WINEPREFIX=$PWD/prefix XDG_RUNTIME_DIR=$PWD/runtime WINESERVER="$bin/wineserver"
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/lvp_icd.json
export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=1
export WINEDLLOVERRIDES='mscoree,mshtml=' WINEDEBUG=-all
[[ -f $VK_DRIVER_FILES ]]
"$bin/wine" --version
x86_64-w64-mingw32-gcc-posix --version | head -1
for name in display check; do
    x86_64-w64-mingw32-gcc-posix -Wall -Wextra -Werror -O2 -Wl,--no-insert-timestamp \
        "$src/display.c" -ld3d11 -ld3d12 -ldxgi -luser32 -o "$name.exe"
done
cmp display.exe check.exe
sha256sum display.exe

export WLR_BACKENDS=headless WLR_HEADLESS_OUTPUTS=1 WLR_RENDERER=pixman
cat >config <<'CONF'
xwayland force
focus_follows_mouse no
mouse_warping none
output HEADLESS-1 resolution 960x640 position 0 0
for_window [title="^E07-DXGI$"] floating enable, border none, move position 48 48
exec echo "$DISPLAY $WAYLAND_DISPLAY $SWAYSOCK" > "$XDG_RUNTIME_DIR/env"
CONF
sway -c "$PWD/config" >sway.log 2>&1 &
wm=$!
trap 'kill "$wm" 2>/dev/null || true' EXIT
for ((i=0; i<150; ++i)); do
    if [[ -s $XDG_RUNTIME_DIR/env ]]; then break; fi
    sleep .1
done
read -r DISPLAY WAYLAND_DISPLAY SWAYSOCK <"$XDG_RUNTIME_DIR/env"
export SWAYSOCK DISPLAY
[[ $DISPLAY =~ ^:[0-9]+$ && -S /tmp/.X11-unix/X${DISPLAY#:} &&
   -S $XDG_RUNTIME_DIR/$WAYLAND_DISPLAY && -S $SWAYSOCK ]]
grep -lx Xwayland /proc/[0-9]*/comm >server
[[ $(wc -l <server) == 1 ]]
swaymsg -t get_version -r | jq -r .human_readable
topology() {
    local expected=$1 i
    for ((i=0; i<60; ++i)); do
        swaymsg -t get_outputs -r | jq -c '[.[]|select(.active)|.name]|sort' >outputs
        xrandr --listactivemonitors >monitors
        if [[ $(cat outputs) == "$expected" ]] &&
            [[ $(head -1 monitors) == "Monitors: $(jq length outputs)" ]]; then
            cat outputs monitors
            return 0
        fi
        sleep .1
    done
    cat outputs monitors
    return 1
}
one='["HEADLESS-1"]'
topology "$one"
vulkaninfo --summary >vk.txt
grep -E 'deviceName.*llvmpipe' vk.txt
grep -E 'apiVersion|driverInfo|deviceType' vk.txt
timeout -k 5 170 "$bin/wine" wineboot -i

cp /lab/vkd3d/d3d12.dll /lab/vkd3d/d3d12core.dll .
cp /usr/lib/dxvk/wine64/dxgi.dll.so dxgi.dll
cp /usr/lib/dxvk/wine64/d3d11.dll.so d3d11.dll
sha256sum -c <<'PINS'
c53ef84c0948df474b71c50c70dfd3e885101af3a5582c276a48e181e760c90b  d3d12.dll
9718e470804f3f1bd78fa2cb6af8dbecbb1b2184d2becab35b513723be8a5340  d3d12core.dll
c971b1435e74d3a871dec12e08d6650ad67b209f72c48f731a960a40f11ebd92  dxgi.dll
eda4d175dfdc5822380f1339b69894980c973539c50ade87a85082d412025636  d3d11.dll
PINS

request() {
    local i
    for ((i=0; i<1800; ++i)); do
        if [[ -f $1.request ]]; then return 0; fi
        if ! kill -0 "$process" 2>/dev/null; then break; fi
        sleep .1
    done
    cat output.txt
    tail -15 loader.txt
    return 1
}

WINEDLLOVERRIDES="$WINEDLLOVERRIDES;dxgi,d3d11,d3d12,d3d12core=n" WINEDEBUG=-all,+loaddll \
    VKD3D_DEBUG=info DXVK_LOG_LEVEL=info DXVK_LOG_PATH="$PWD" \
    timeout -k 5 215 "$bin/wine" "$PWD/display.exe" >output.txt 2>loader.txt &
process=$!
request add
swaymsg create_output
swaymsg output HEADLESS-2 resolution 800x600 position 960 0
topology '["HEADLESS-1","HEADLESS-2"]'
touch add.done
request remove
swaymsg output HEADLESS-2 disable
topology "$one"
touch remove.done
rc=0
wait "$process" || rc=$?
timeout -k 5 60 "$WINESERVER" -w
cat output.txt
grep -Ei 'loaddll:build_module Loaded .*(dxgi|d3d11|d3d12(core)?|winevulkan|winex11)\.dll|vkd3d-proton - |llvmpipe|:err:' loader.txt | head -24 || true
grep -Eh 'DXVK: |llvmpipe|err:' display*.log | head -12 || true
(( rc == 0 ))
for mod in dxgi d3d11 d3d12 d3d12core; do
    grep -Fi "e07\\\\$mod.dll" loader.txt |
        grep -E 'loaddll:build_module Loaded .*: native$' >/dev/null
done
grep -Eiq 'loaddll:build_module Loaded .*winex11\.drv.*: builtin$' loader.txt
grep -Eiq 'loaddll:build_module Loaded .*winevulkan\.dll.*: builtin$' loader.txt
grep -q 'vkd3d-proton - build:' loader.txt
grep -Eq 'DXVK: 2\.6\.0[[:space:]]*$' display*.log
for api in 11 12; do
    [[ $(grep -c "^D3D$api .* Present 00000000 count" output.txt) == 4 ]]
done
echo 'E07 shared DXGI checks passed'
