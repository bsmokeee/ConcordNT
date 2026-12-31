#!/bin/bash
# SPDX-License-Identifier: MIT
# Only inside the isolated, offline E12 guest, under a fresh Xvfb.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C TZ=UTC
[[ $EUID != 0 && ${E12_GUEST-} == isolated && ! -e /dev/dri && ! -e /dev/snd ]]
[[ $HOME == /* && -O $HOME && ! -L $HOME && ${DISPLAY-} =~ ^:[0-9]+$ ]]
bin=${CONCORDNT_WINE_BIN:?absolute path to the B01 Wine binaries}
[[ $bin == /* ]]
src=$(cd "$(dirname "$0")" && pwd)
(
    cd "$bin"
    sha256sum -c <<'PINS'
0f3a7085de3c80201caa35015d70304f88872727e709002b2f73b5537b796c7b  wine
5cd165352a18c7992b10bcf66aa5a0df8d6f00dbe03271f03d4f56dbd84d5673  wineserver
PINS
)
mkdir "$HOME/e12"
cd "$HOME/e12"
mkdir prefix runtime
export WINEPREFIX=$PWD/prefix XDG_RUNTIME_DIR=$PWD/runtime WINESERVER="$bin/wineserver"
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/lvp_icd.json
export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=1
export WINEDLLOVERRIDES='mscoree,mshtml=' WINEDEBUG=-all
[[ -f $VK_DRIVER_FILES ]]
for name in query check; do
    x86_64-w64-mingw32-gcc-posix -Wall -Wextra -Werror -O2 -Wl,--no-insert-timestamp \
        "$src/query.c" -ld3d11 -ld3d12 -ldxgi -o "$name.exe"
done
cmp query.exe check.exe
sha256sum query.exe
env -u DISPLAY vulkaninfo --summary >vk.txt
grep -E 'deviceName.*llvmpipe' vk.txt
grep -E 'deviceType.*PHYSICAL_DEVICE_TYPE_CPU' vk.txt
grep -E 'apiVersion|driverInfo' vk.txt
timeout -k 5 180 "$bin/wine" wineboot -i

cp /lab/vkd3d/d3d12.dll /lab/vkd3d/d3d12core.dll .
cp /usr/lib/dxvk/wine64/dxgi.dll.so dxgi.dll
cp /usr/lib/dxvk/wine64/d3d11.dll.so d3d11.dll
sha256sum -c <<'PINS'
c53ef84c0948df474b71c50c70dfd3e885101af3a5582c276a48e181e760c90b  d3d12.dll
9718e470804f3f1bd78fa2cb6af8dbecbb1b2184d2becab35b513723be8a5340  d3d12core.dll
c971b1435e74d3a871dec12e08d6650ad67b209f72c48f731a960a40f11ebd92  dxgi.dll
eda4d175dfdc5822380f1339b69894980c973539c50ade87a85082d412025636  d3d11.dll
PINS

rc=0
WINEDLLOVERRIDES="$WINEDLLOVERRIDES;dxgi,d3d11,d3d12,d3d12core=n" WINEDEBUG=-all,+loaddll \
    VKD3D_DEBUG=info DXVK_LOG_LEVEL=info DXVK_LOG_PATH="$PWD" \
    timeout -k 5 130 "$bin/wine" "$PWD/query.exe" >output.txt 2>loader.txt || rc=$?
timeout -k 5 60 "$WINESERVER" -w
cat output.txt
grep -Ei 'loaddll:build_module Loaded .*(d3d11|d3d12(core)?|dxgi|winevulkan)\.dll|vkd3d-proton - |:err:' loader.txt |
    head -24 || true
grep -Eh 'DXVK: |llvmpipe|err:' query*.log | head -10 || true
(( rc == 0 ))
for mod in dxgi d3d11 d3d12 d3d12core; do
    grep -Fi "e12\\\\$mod.dll" loader.txt |
        grep -E 'loaddll:build_module Loaded .*: native$' >/dev/null
done
grep -Eiq 'loaddll:build_module Loaded .*winevulkan\.dll.*: builtin$' loader.txt
grep -q 'vkd3d-proton - build: 16ff748bd71a866' loader.txt
grep -Eq 'DXVK: 2\.6\.0[[:space:]]*$' query*.log
grep -q 'same adapter, query only' output.txt
echo 'E12 query checks passed'
