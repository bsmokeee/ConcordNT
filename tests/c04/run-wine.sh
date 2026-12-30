#!/bin/bash
# SPDX-License-Identifier: MIT
# For the dedicated C04 lab only. Use a private account and initialized prefix.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C TZ=UTC
umask 077
[[ $EUID != 0 && $1 = /* && $2 = /* && $3 = /* ]]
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
[[ -f $art/c04.exe && ! -L $art/c04.exe ]]
mkdir -- "$out"
(cd "$art" && sha256sum c04.exe) >"$out/build.sha256"
cmp "$expected" "$out/build.sha256"
peer=$3
[[ -d $peer && ! -L $peer && ! -O $peer && -r $peer && -x $peer && ! -w $peer ]]
[[ $(stat -c %a "$peer") == 755 && $(realpath -e "$peer") == "$peer" ]]
owner=$(stat -c %u "$peer")
[[ $owner != 0 && $owner != "$EUID" ]]
for pair in public:644 private:600; do
    file=$peer/${pair%:*}.dat
    [[ -f $file && ! -L $file && $(stat -c '%u:%a' "$file") == "$owner:${pair#*:}" ]]
done
# Native Linux controls for the very same paths and effective user.
printf 'public\n' | cmp - "$peer/public.dat"
[[ ! -e $peer/PUBLIC.DAT ]]
if cat "$peer/private.dat" >/dev/null 2>&1; then exit 1; fi
if ( : >> "$peer/public.dat" ) 2>/dev/null; then exit 1; fi
printf 'uid=%s owner=%s public=read-only private=denied\n' "$EUID" "$owner"

mkdir "$out/files"
for name in files peer; do
    args=()
    work=$out/files
    if [[ $name = peer ]]; then
        work=$peer
        args=(--peer)
    fi
    (
        cd "$work"
        rc=0
        timeout -k 3 60 env -i PATH="$PATH" HOME="$HOME" LC_ALL=C.UTF-8 TZ=UTC \
            WINEPREFIX="$WINEPREFIX" WINESERVER="$bin/wineserver" \
            WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml=' \
            "$bin/wine" "$art/c04.exe" "${args[@]}" </dev/null \
            >"$out/$name.out" 2>"$out/$name.err" || rc=$?
        printf '%d\n' "$rc" >"$out/$name.exit"
        find . -mindepth 1 -printf '%P\0' | sort -z >"$out/$name.files"
    )
done
(cd "$art" && sha256sum c04.exe) | cmp "$out/build.sha256" -
