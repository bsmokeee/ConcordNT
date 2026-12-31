#!/bin/bash
# SPDX-License-Identifier: MIT
# Only inside the isolated, offline E01 guest, under a fresh Xvfb.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C TZ=UTC
[[ $EUID != 0 && ${E01_GUEST-} == isolated && ! -e /dev/dri && ! -e /dev/snd ]]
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
e9e2ee0983a5acd1745f1a39c8c4a0697339d3a0eb1c7209774ef146218339c1  d3d10core.dll.so
eda4d175dfdc5822380f1339b69894980c973539c50ade87a85082d412025636  d3d11.dll.so
49da6ca468292053ed0fc02cf41a59e8c23b60c03664879275cb5603fb51119c  d3d8.dll.so
8eb8e3ca5ca2eec41ad4c96af6e05d31fe04bbf585a11573c1ddbf90265f391b  d3d9.dll.so
c971b1435e74d3a871dec12e08d6650ad67b209f72c48f731a960a40f11ebd92  dxgi.dll.so
PINS
)
mkdir "$HOME/e01"
cd "$HOME/e01"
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

for api in 8 9 10 11; do
    libs=(-luser32)
    if [[ $api != 8 ]]; then libs+=("-ld3d$api"); fi
    for name in frame check; do
        x86_64-w64-mingw32-gcc-posix -Wall -Wextra -Werror -O2 -Wl,--no-insert-timestamp \
            -DAPI="$api" "$src/frames.c" "${libs[@]}" -o "$name$api.exe"
    done
    cmp "frame$api.exe" "check$api.exe"
    sha256sum "frame$api.exe"
done

timeout -k 5 180 "$bin/wine" wineboot -i
run_case() (
    local api=$1 arm=$2 mod rc=0
    local -a modules
    case $api in
        8)  modules=(d3d8 d3d9) ;;
        9)  modules=(d3d9) ;;
        10) modules=(d3d10core d3d11 dxgi) ;;
        11) modules=(d3d11 dxgi) ;;
    esac
    mkdir "$arm$api" || return 1
    cd "$arm$api" || return 1
    cp "../frame$api.exe" frame.exe || return 1
    if [[ $arm == dxvk ]]; then
        for mod in "${modules[@]}"; do
            cp "$dlls/$mod.dll.so" "$mod.dll" || return 1
            cmp "$dlls/$mod.dll.so" "$mod.dll" || return 1
            WINEDLLOVERRIDES+=";$mod=n"
        done
        export DXVK_LOG_LEVEL=info DXVK_LOG_PATH=$PWD WINEDEBUG=-all,+loaddll
    else
        export WINEDEBUG=-all,+loaddll,+d3d
    fi
    printf '\n%s D3D%s\n' "$arm" "$api"
    timeout -k 5 90 "$bin/wine" "$PWD/frame.exe" >frames.txt 2>loader.txt || rc=$?
    cat frames.txt
    grep -Ei 'loaddll:.*(d3d(8|9|10(core)?|11)|dxgi|wined3d)\.dll|GL_RENDERER:' loader.txt | head -15 || true
    if [[ $arm == dxvk ]]; then
        grep -Eh 'DXVK:|llvmpipe|err:' ./*.log | head -12 || true
    fi
    if (( rc != 0 )); then
        echo "Execution failed $rc"
        tail -6 loader.txt
        return 1
    fi
    for i in 0 1 2; do
        grep -Eq "^D3D$api frame $i RGB 3072/3072, wrong frame rejected[[:space:]]*$" frames.txt || return 1
    done
    if [[ $arm == dxvk ]]; then
        for mod in "${modules[@]}"; do
            grep -Fi "dxvk$api\\\\$mod.dll" loader.txt |
                grep -E 'loaddll:build_module Loaded .*: native$' >/dev/null || return 1
        done
        # Wine's d3d10.dll imports wined3d even with native d3d10core.
        if [[ $api == 10 ]]; then
            grep -Eiq 'loaddll:build_module Loaded .*d3d10\.dll.*: builtin$' loader.txt || return 1
        elif grep -Eiq 'loaddll:.*wined3d\.dll' loader.txt; then
            return 1
        fi
        # DXVK writes CRLF even when its logs are read from Linux.
        grep -Eq 'DXVK: 2\.6\.0[[:space:]]*$' ./*.log || return 1
        grep -Eq 'Device *: llvmpipe' ./*.log || return 1
    else
        grep -Eiq "loaddll:build_module Loaded .*d3d$api\.dll.*: builtin$" loader.txt || return 1
        grep -Eiq 'loaddll:build_module Loaded .*wined3d\.dll.*: builtin$' loader.txt || return 1
        grep -q 'GL_RENDERER: .*llvmpipe' loader.txt || return 1
    fi
    echo "$arm D3D$api verified"
)
failed=0
for api in 8 9 10 11; do
    for arm in stock dxvk; do
        run_case "$api" "$arm" || { echo "$arm D3D$api failed"; failed=1; }
    done
    cmp "stock$api/frames.txt" "dxvk$api/frames.txt" || failed=1
done
timeout -k 5 60 "$WINESERVER" -w
(( failed == 0 ))
echo 'E01 all four pairs passed'
