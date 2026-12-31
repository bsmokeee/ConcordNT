#!/bin/bash
# SPDX-License-Identifier: MIT
# E06, offline guest only. Use the two unchanged E01/E02 console fixtures.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C TZ=UTC
[[ $UID == 1208 && $HOME == /home/a04/winelab && $(ls /sys/class/net) == lo ]]
[[ ! -e /dev/dri && ! -e /dev/snd && $DISPLAY == :77 ]]
grep -qw 'concordnt.e06=1' /proc/cmdline
src=/lab/e06
state=/lab/app-state
bin=/home/a04/stock/opt/wine-stable/bin
set_id=wine11-dxvk2.6-vkd3d3.2

resolve() {
    local path=$1 arch=$2 requested=$3 digest row
    [[ -f $path && ! -L $path ]] || return 1
    digest=$(sha256sum <"$path") || return 1
    # Exactly one complete record must name the reviewed bytes.
    row=$(awk -F '\t' -v h="${digest%% *}" '
        $1 == h { count++; if (NF == 5) print }
        END { if (count != 1) exit 1 }
    ' "$src/profiles.tsv") || return 1
    local pin id abi runtime modules
    IFS=$'\t' read -r pin id abi runtime modules <<<"$row" || return 1
    [[ $arch == amd64 && $abi == "$arch" && $runtime == "$set_id" &&
       $requested == "$runtime" ]] || return 1
    case "$id/$modules" in
        frames/dxgi,d3d11|scene/dxgi,d3d12,d3d12core) ;;
        *) return 1 ;;
    esac
    printf '%s\n' "$row"
}

component() {
    case "$1" in
        dxgi|d3d11) printf '/usr/lib/dxvk/wine64/%s.dll.so\n' "$1" ;;
        d3d12|d3d12core) printf '/lab/vkd3d/%s.dll\n' "$1" ;;
        *) return 1 ;;
    esac
}

locked() {
    local file=$1 row pin id abi runtime modules mod rc=0
    row=$(resolve "$file" amd64 "$set_id")
    IFS=$'\t' read -r pin id abi runtime modules <<<"$row"
    local profile="$HOME/.concordnt-apps/$id/active"
    [[ $WINEPREFIX == "$profile/prefix" && $XDG_DATA_HOME == "$profile/data" &&
       $XDG_CACHE_HOME == "$profile/cache" ]]
    printf '%s\n' "$id" >"$XDG_DATA_HOME/document"
    mkdir "$XDG_CACHE_HOME/$id"
    cd "$XDG_CACHE_HOME/$id"
    cp "$file" sample.exe
    echo "$pin  sample.exe" | sha256sum -c -
    local -a dlls
    IFS=, read -ra dlls <<<"$modules"
    for mod in "${dlls[@]}"; do
        cp "$(component "$mod")" "$mod.dll"
        cmp "$(component "$mod")" "$mod.dll"
    done
    sha256sum *.dll
    export WINESERVER="$bin/wineserver"
    export WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml='
    export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/lvp_icd.json
    export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=1
    # Retain the original samples' offline guest checks.
    if [[ $id == frames ]]; then export E01_GUEST=isolated; else export E02_GUEST=isolated; fi
    timeout -k 5 180 "$bin/wine" wineboot -i || rc=$?
    if (( rc == 0 )); then
        WINEDEBUG=-all,+loaddll WINEDLLOVERRIDES="$WINEDLLOVERRIDES;$modules=n" \
            DXVK_LOG_PATH="$PWD" DXVK_LOG_LEVEL=info VKD3D_DEBUG=info \
            timeout -k 5 170 "$bin/wine" "$PWD/sample.exe" >output 2>trace || rc=$?
    fi
    timeout -k 5 60 "$WINESERVER" -w
    if (( rc != 0 )); then
        echo "$id failed with status $rc"
        cat output || true
        tail -15 trace || true
        return "$rc"
    fi
    cat output
    for mod in "${dlls[@]}"; do
        cmp "$(component "$mod")" "$mod.dll"
        grep -Fi "cache\\\\$id\\\\$mod.dll\"" trace |
            grep -E 'loaddll:build_module Loaded .*: native$'
    done
    if [[ $id == frames ]]; then
        grep -Eh 'DXVK: 2\.6\.0[[:space:]]*$' ./*.log
        grep -Eh 'Device *: llvmpipe' ./*.log
        for i in 0 1 2; do
            grep -Eq "^D3D11 frame $i RGB 3072/3072, wrong frame rejected[[:space:]]*$" output
        done
    else
        grep -F 'vkd3d-proton - build: 16ff748bd71a866' trace
        grep -Fq 'DXGI llvmpipe and D3D12 device LUID matched' output
        grep -Fq 'ClearRenderTargetView in d3d12core.dll' output
        grep -Fq 'Direct queue fence 1 completed' output
        grep -Fq 'RGBA pixels red=523 green=672 blue=1766' output
    fi
    echo "PASS $id $runtime $modules"
}

if [[ $# == 2 && $1 == locked ]]; then
    locked "$2"
    exit
fi
[[ $# == 0 && ! -e $HOME/.concordnt-apps && ! -L $HOME/.concordnt-apps ]]
cd "$HOME"
sha256sum -c "$src/runtime.sha256"
mkdir runtime
export XDG_RUNTIME_DIR=$PWD/runtime
cc=(x86_64-w64-mingw32-gcc-posix -Wall -Wextra -Werror -O2 -Wl,--no-insert-timestamp)
"${cc[@]}" -DAPI=11 /lab/e01/frames.c -luser32 -ld3d11 -o frame11.exe
"${cc[@]}" /lab/e02/scene.c -ld3d12 -ldxgi -o scene.exe
sha256sum frame11.exe scene.exe

refusals() {
    if resolve frame11.exe i386 "$set_id" || resolve scene.exe amd64 different ||
       resolve "$src/profiles.tsv" amd64 "$set_id"; then
        echo 'Unexpected resolution' >&2
        exit 1
    fi
    echo 'PASS unsupported architecture, set conflict and unknown content refused'
}
refusals
[[ ! -e $HOME/.concordnt-apps ]]
for file in scene.exe frame11.exe; do
    row=$(resolve "$file" amd64 "$set_id")
    IFS=$'\t' read -r pin id abi runtime modules <<<"$row"
    echo "Resolved $row"
    "$state" create "$id"
    "$state" with "$id" /bin/bash "$src/run.sh" locked "$PWD/$file"
done
refusals
a=.concordnt-apps/frames/active
b=.concordnt-apps/scene/active
[[ ! $a/prefix -ef $b/prefix && -s $a/prefix/system.reg && -s $b/prefix/system.reg ]]
[[ $(<"$a/data/document") == frames && $(<"$b/data/document") == scene ]]
cmp "$a/cache/frames/dxgi.dll" "$b/cache/scene/dxgi.dll"
[[ -z ${WINEDLLOVERRIDES-} && -z ${WINEPREFIX-} ]]
echo 'PASS separate profiles, retained data, identical DXGI and scoped overrides'
echo 'E06 checks passed'
