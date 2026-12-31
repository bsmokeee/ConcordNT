#!/bin/bash
# SPDX-License-Identifier: MIT
# Only inside the isolated, offline E02 guest, under a fresh Xvfb.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C TZ=UTC
[[ $EUID != 0 && ${E02_GUEST-} == isolated && ! -e /dev/dri && ! -e /dev/snd ]]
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
mkdir "$HOME/e02"
cd "$HOME/e02"
mkdir prefix runtime
export WINEPREFIX=$PWD/prefix XDG_RUNTIME_DIR=$PWD/runtime WINESERVER="$bin/wineserver"
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/lvp_icd.json
export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=1
export WINEDLLOVERRIDES='mscoree,mshtml=' WINEDEBUG=-all
[[ -f $VK_DRIVER_FILES ]]
vulkaninfo >vk.txt
grep -E 'deviceName.*llvmpipe' vk.txt
grep -E 'apiVersion|driverInfo|samplerMirrorClampToEdge |shaderDrawParameters |VK_EXT_robustness2 |VK_KHR_push_descriptor |maxDescriptorSetUpdateAfterBind(Samplers|SampledImages|StorageBuffers|StorageImages) ' vk.txt

for name in scene check; do
    x86_64-w64-mingw32-gcc-posix -Wall -Wextra -Werror -O2 -Wl,--no-insert-timestamp \
        "$src/scene.c" -ld3d12 -ldxgi -o "$name.exe"
done
cmp scene.exe check.exe
sha256sum scene.exe
timeout -k 5 180 "$bin/wine" wineboot -i

# Only this process sees these three app-local native DLLs.
cp /lab/vkd3d/d3d12.dll /lab/vkd3d/d3d12core.dll .
cp /usr/lib/dxvk/wine64/dxgi.dll.so dxgi.dll
sha256sum -c <<'PINS'
c53ef84c0948df474b71c50c70dfd3e885101af3a5582c276a48e181e760c90b  d3d12.dll
9718e470804f3f1bd78fa2cb6af8dbecbb1b2184d2becab35b513723be8a5340  d3d12core.dll
c971b1435e74d3a871dec12e08d6650ad67b209f72c48f731a960a40f11ebd92  dxgi.dll
PINS
rc=0
WINEDLLOVERRIDES="$WINEDLLOVERRIDES;dxgi,d3d12,d3d12core=n" WINEDEBUG=-all,+loaddll \
    VKD3D_DEBUG=trace DXVK_LOG_LEVEL=info DXVK_LOG_PATH="$PWD" \
    timeout -k 5 150 "$bin/wine" "$PWD/scene.exe" >output.txt 2>trace.txt || rc=$?
timeout -k 5 60 "$WINESERVER" -w
cat output.txt
grep -Ei 'loaddll:build_module Loaded .*(d3d12(core)?|dxgi|winevulkan)\.dll|vkd3d-proton - |llvmpipe|ClearRenderTargetView|ExecuteCommandLists|:err:|:warn:' trace.txt |
    head -48 || true
if (( rc != 0 )); then
    tail -12 trace.txt
    exit "$rc"
fi
for mod in d3d12 d3d12core dxgi; do
    grep -Fi "e02\\\\$mod.dll" trace.txt |
        grep -E 'loaddll:build_module Loaded .*: native$' >/dev/null
done
grep -q 'vkd3d-proton - build:' trace.txt
grep -iq llvmpipe trace.txt
grep -q 'ClearRenderTargetView in d3d12core.dll' output.txt
grep -q 'Direct queue fence 1 completed' output.txt
grep -q 'RGBA pixels red=523 green=672 blue=1766' output.txt
echo 'E02 offscreen scene passed'
