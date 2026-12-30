#!/bin/bash
# SPDX-License-Identifier: MIT
# Fresh lab account and private prefix. The module/device setup is external.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8 TZ=UTC
bin=${CONCORDNT_WINE_BIN:?stock Wine 11.0 bin directory}
art=$1 out=$2 mode=$3
[[ $EUID != 0 && $bin = /* && $art = /* && $out = /* ]]
[[ ${WINEPREFIX:?} = /* && -O $WINEPREFIX && -f $WINEPREFIX/system.reg ]]
[[ ! -L $art/c02.exe && -f $art/c02.exe ]]
case $mode in
    ntsync) [[ -c /dev/ntsync && -r /dev/ntsync ]] ;;
    fallback) [[ ! -e /dev/ntsync && ! -L /dev/ntsync ]] ;;
    *) exit 64 ;;
esac
expected=$(cd "$(dirname "$0")" && pwd)/expected.sha256
(
    cd "$bin"
    sha256sum -c <<'PINS'
0f3a7085de3c80201caa35015d70304f88872727e709002b2f73b5537b796c7b  wine
5cd165352a18c7992b10bcf66aa5a0df8d6f00dbe03271f03d4f56dbd84d5673  wineserver
PINS
)
mkdir -- "$out"
(cd "$art" && sha256sum c02.exe) >"$out/build.sha256"
cmp "$expected" "$out/build.sha256"
mkdir "$out/work" "$out/log"
cd "$out/work"
clean=(env -i PATH="$PATH" HOME="$HOME" LC_ALL=C.UTF-8 TZ=UTC
       WINEPREFIX="$WINEPREFIX" WINESERVER="$bin/wineserver"
       WINEDEBUG=-all WINEDLLOVERRIDES=mscoree,mshtml=)
for name in trace cases timing; do
    args=()
    tracer=()
    if [[ $name = trace ]]; then
        tracer=(strace -ff -qq -X verbose -e trace=openat,ioctl -o "$out/log/calls")
    elif [[ $name = timing ]]; then
        args=(--measure)
    fi
    rc=0
    timeout -k 5 160 "${clean[@]}" "${tracer[@]}" "$bin/wine" "$art/c02.exe" "${args[@]}" \
        </dev/null >"$out/$name.out" 2>"$out/$name.err" || rc=$?
    printf '%d\n' "$rc" >"$out/$name.exit"
    timeout -k 4 45 "${clean[@]}" "$bin/wineserver" -w
done
find . -mindepth 1 -print0 >"$out/leftovers"
(cd "$art" && sha256sum c02.exe) | cmp "$out/build.sha256" -
