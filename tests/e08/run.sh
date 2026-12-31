#!/bin/bash
# SPDX-License-Identifier: MIT
# Only inside the isolated, offline E08 guest, under a fresh Xvfb.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C TZ=UTC
[[ $EUID != 0 && ${E08_GUEST-} == isolated && ! -e /dev/dri && ! -e /dev/snd ]]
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
dlls=/usr/lib/dxvk/wine64
(
    cd "$dlls"
    sha256sum -c <<'PINS'
eda4d175dfdc5822380f1339b69894980c973539c50ade87a85082d412025636  d3d11.dll.so
c971b1435e74d3a871dec12e08d6650ad67b209f72c48f731a960a40f11ebd92  dxgi.dll.so
PINS
)
mkdir "$HOME/e08"
cd "$HOME/e08"
mkdir prefix runtime
export WINEPREFIX=$PWD/prefix XDG_RUNTIME_DIR=$PWD/runtime WINESERVER="$bin/wineserver"
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/lvp_icd.json
export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=1
export WINEDLLOVERRIDES='mscoree,mshtml=' WINEDEBUG=-all
[[ -f $VK_DRIVER_FILES ]]
glxinfo -B >gl.txt
vulkaninfo --summary >vk.txt
grep 'OpenGL renderer string: llvmpipe' gl.txt
grep -E 'deviceName.*llvmpipe' vk.txt
grep -E 'apiVersion|driverInfo' vk.txt

for name in draw repeat; do
    x86_64-w64-mingw32-gcc-posix -Wall -Wextra -Werror -O2 -Wl,--no-insert-timestamp \
        "$src/shaders.c" -ld3d11 -ld3dcompiler_47 -o "$name.exe"
done
cmp draw.exe repeat.exe
sha256sum draw.exe
timeout -k 5 180 "$bin/wine" wineboot -i

run_case() (
    local arm=$1 mod rc=0
    mkdir "$arm"
    cd "$arm"
    cp ../draw.exe .
    WINEDLLOVERRIDES+=';d3dcompiler_47=b'
    if [[ $arm == dxvk ]]; then
        for mod in d3d11 dxgi; do
            cp "$dlls/$mod.dll.so" "$mod.dll"
            cmp "$dlls/$mod.dll.so" "$mod.dll"
            WINEDLLOVERRIDES+=";$mod=n"
        done
        export DXVK_LOG_LEVEL=info DXVK_LOG_PATH=$PWD WINEDEBUG=-all,+loaddll
    else
        export WINEDEBUG=-all,+loaddll,+d3d
    fi
    printf '\n%s D3D11\n' "$arm"
    timeout -k 5 95 "$bin/wine" "$PWD/draw.exe" >result.txt 2>loader.txt || rc=$?
    cat result.txt
    grep -Ei 'loaddll:.*(d3dcompiler_47|d3d11|dxgi|wined3d)\.dll|GL_RENDERER:' loader.txt | head -15 || true
    if [[ $arm == dxvk ]]; then
        grep -Eh 'DXVK:|llvmpipe|err:' ./*.log | head -12 || true
    fi
    if (( rc != 0 )); then
        echo "Execution failed $rc"
        tail -8 loader.txt
        exit 1
    fi
    grep -Eiq 'loaddll:build_module Loaded .*d3dcompiler_47\.dll.*: builtin$' loader.txt
    grep -Eq '^Draw in d3d11\.dll[[:space:]]*$' result.txt
    for i in 0 1; do
        grep -Eq "^draw $i RGBA 703/703 opposite 0[[:space:]]*$" result.txt
    done
    if [[ $arm == dxvk ]]; then
        # The built-in compiler can itself load WineD3D. Identify Draw separately.
        for mod in d3d11 dxgi; do
            grep -Fi "dxvk\\\\$mod.dll" loader.txt |
                grep -E 'loaddll:build_module Loaded .*: native$' >/dev/null
        done
        grep -Eq 'DXVK: 2\.6\.0[[:space:]]*$' ./*.log
        grep -Eq 'Device *: llvmpipe' ./*.log
    else
        for mod in d3d11 dxgi wined3d; do
            grep -Eiq "loaddll:build_module Loaded .*$mod\.dll.*: builtin$" loader.txt
        done
        grep -q 'GL_RENDERER: .*llvmpipe' loader.txt
    fi
    sha256sum position.dxbc red.dxbc cyan.dxbc
    echo "$arm verified"
)
run_case stock
run_case dxvk
for file in result.txt position.dxbc red.dxbc cyan.dxbc; do
    cmp "stock/$file" "dxvk/$file"
done
timeout -k 5 60 "$WINESERVER" -w
echo 'E08 both shader paths passed'
