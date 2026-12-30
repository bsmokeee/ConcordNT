#!/bin/bash
# SPDX-License-Identifier: MIT
# For the dedicated C03 lab only. Use a private account and initialized prefix.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C TZ=UTC
umask 077
[[ $EUID != 0 && $1 = /* && $2 = /* ]]
bin=${CONCORDNT_WINE_BIN:?Wine 11.0 bin directory}
[[ $bin = /* && ${WINEPREFIX:?private prefix} = /* && -f $WINEPREFIX/system.reg ]]
verify() {
    local sum
    [[ -f $1 && ! -L $1 ]]
    sum=$(sha256sum < "$1")
    [[ ${sum%% *} = "$2" ]]
}
verify "$bin/wine" 0f3a7085de3c80201caa35015d70304f88872727e709002b2f73b5537b796c7b
verify "$bin/wineserver" 5cd165352a18c7992b10bcf66aa5a0df8d6f00dbe03271f03d4f56dbd84d5673
art=$1
out=$2
expected=$(cd "$(dirname "$0")" && pwd)/expected.sha256
[[ -f $art/c03.exe && ! -L $art/c03.exe ]]
mkdir -- "$out"
(cd "$art" && sha256sum c03.exe) >"$out/build.sha256"
cmp "$expected" "$out/build.sha256"
for name in process unknown; do
    args=()
    if [[ $name = unknown ]]; then args=(unknown); fi
    mkdir "$out/$name"
    (
        cd "$out/$name"
        rc=0
        timeout -k 3 40 env -i PATH="$PATH" HOME="$HOME" LC_ALL=C TZ=UTC \
            WINEPREFIX="$WINEPREFIX" WINESERVER="$bin/wineserver" \
            WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml=' \
            "$bin/wine" "$art/c03.exe" "${args[@]}" </dev/null \
            >"../$name.out" 2>"../$name.err" || rc=$?
        printf '%d\n' "$rc" >"../$name.exit"
        find . -mindepth 1 -print0 >"../$name.files"
    )
done
(cd "$art" && sha256sum c03.exe) | cmp "$out/build.sha256" -
