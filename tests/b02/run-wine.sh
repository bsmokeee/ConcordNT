#!/bin/bash
# SPDX-License-Identifier: MIT
# Run only freshly built B02 files under a disposable unprivileged lab account.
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
[[ -f $art/b02.exe && ! -L $art/b02.exe && -f $art/b02-peer.dll && ! -L $art/b02-peer.dll ]]
mkdir -- "$out"
(cd "$art" && sha256sum b02.exe b02-peer.dll) >"$out/pair.sha256"
cmp "$expected" "$out/pair.sha256"
for name in imports relocation calling exception tls unknown; do
    mkdir "$out/$name"
    (
        cd "$out/$name"
        rc=0
        timeout -k 3 30 env -i PATH="$PATH" HOME="$HOME" LC_ALL=C TZ=UTC \
            WINEPREFIX="$WINEPREFIX" WINESERVER="$bin/wineserver" \
            WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml=' \
            "$bin/wine" "$art/b02.exe" "$name" </dev/null \
            >"../$name.out" 2>"../$name.err" || rc=$?
        printf '%d\n' "$rc" >"../$name.exit"
        find . -mindepth 1 -print0 >"../$name.files"
    )
done
(cd "$art" && sha256sum b02.exe b02-peer.dll) | cmp "$out/pair.sha256" -
