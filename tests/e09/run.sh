#!/bin/bash
# SPDX-License-Identifier: MIT
# Only inside the isolated, offline E09 guest, under a fresh Xvfb.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C TZ=UTC
[[ $EUID != 0 && ${E09_GUEST-} == isolated && ! -e /dev/dri && ! -e /dev/snd ]]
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
mkdir "$HOME/e09"
cd "$HOME/e09"
mkdir prefix runtime
export WINEPREFIX=$PWD/prefix XDG_RUNTIME_DIR=$PWD/runtime WINESERVER="$bin/wineserver"
export WINEDLLOVERRIDES='mscoree,mshtml=' WINEDEBUG=-all
export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=1
glxinfo -B >gl.txt
grep 'OpenGL renderer string: llvmpipe' gl.txt
for name in legacy repeat; do
    x86_64-w64-mingw32-gcc-posix -Wall -Wextra -Werror -O2 -Wl,--no-insert-timestamp \
        "$src/legacy.c" "$src/transform.c" -lddraw -ldxguid -ld3dx9_43 -o "$name.exe"
done
cmp legacy.exe repeat.exe
sha256sum legacy.exe
timeout -k 5 180 "$bin/wine" wineboot -i
rc=0
WINEDEBUG=-all,+loaddll,+d3d WINEDLLOVERRIDES='mscoree,mshtml=;ddraw,d3dx9_43=b' \
    timeout -k 5 110 "$bin/wine" "$PWD/legacy.exe" >result.txt 2>loader.txt || rc=$?
cat result.txt
grep -Ei 'loaddll:.*(d3dx9_43|ddraw|wined3d)\.dll|GL_RENDERER:' loader.txt | head -14 || true
if (( rc != 0 )); then
    echo "Execution failed $rc"
    tail -6 loader.txt
    exit 1
fi
for mod in ddraw d3dx9_43 wined3d; do
    grep -Eiq "loaddll:build_module Loaded .*$mod\.dll.*: builtin$" loader.txt
done
grep -q 'GL_RENDERER: .*llvmpipe' loader.txt
grep -F 'D3DX9_43 translation and inverse passed, singular rejected' result.txt >/dev/null
grep -F 'P8 indices 117/117 entry 42 RGB 19 71 201' result.txt >/dev/null
grep -F 'D3D7 triangle red 64/64 outside blue 64/64' result.txt >/dev/null
timeout -k 5 60 "$WINESERVER" -w
echo 'E09 legacy checks passed'
