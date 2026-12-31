#!/bin/bash
# SPDX-License-Identifier: MIT
# Only in a fresh, unprivileged, offline Ubuntu guest with the B01 runtime.
set -euo pipefail
umask 077
tool=${1:?absolute path to tools/app-state}
bin=${CONCORDNT_WINE_BIN:?absolute path to verified Wine 11.0 bin}
[[ $EUID != 0 && $tool == /* && -x $tool && $bin == /* && $HOME == /* ]]
[[ ! -e $HOME/.concordnt-apps && ! -L $HOME/.concordnt-apps ]]
export PATH=/usr/bin:/bin LC_ALL=C TZ=UTC
here=$(cd "$(dirname "$0")" && pwd)
dir=$HOME/c05
mkdir "$dir"
cd "$dir"
mkdir first second runtime
(
    cd "$bin"
    sha256sum -c <<'PINS'
0f3a7085de3c80201caa35015d70304f88872727e709002b2f73b5537b796c7b  wine
5cd165352a18c7992b10bcf66aa5a0df8d6f00dbe03271f03d4f56dbd84d5673  wineserver
PINS
)
for copy in first second; do
    x86_64-w64-mingw32-gcc-posix -Wall -Wextra -Werror -O2 -municode \
        -Wl,--no-insert-timestamp "$here/lifecycle.c" -ladvapi32 -o "$copy/test.exe"
done
cmp first/test.exe second/test.exe
sha256sum first/test.exe
"$tool" create first
"$tool" create second

# Retain each B03 lock through wineserver exit, even if the client failed.
run() {
    "$tool" with "$1" /bin/bash -eu -c '
        export WINESERVER="$1/wineserver" WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml="
        export XDG_RUNTIME_DIR="$2/runtime" C05_LAB=isolated
        rc=0
        timeout -k 5 150 "$1/wine" "$2/first/test.exe" "$3" </dev/null || rc=$?
        timeout -k 5 45 "$WINESERVER" -w || exit 70
        exit "$rc"
    ' _ "$bin" "$dir" "$2"
}
run first seed-a
run second seed-b
run first exercise
run second verify-b
run first verify-a
[[ ! -e $HOME/.wine ]]
echo 'C05: independent prefixes, demand start, clean stop, worker exit, restart and removal passed'
