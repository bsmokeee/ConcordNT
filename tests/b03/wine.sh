#!/bin/bash
# SPDX-License-Identifier: MIT
# Use a fresh home separate from lifecycle.sh. Use a verified B01 runtime.
set -euo pipefail
umask 077
tool=$1
bin=${CONCORDNT_WINE_BIN:?}
here=$(cd "$(dirname "$0")" && pwd)
[[ $EUID != 0 && $tool == /* && -x $tool && $bin == /* ]]
export LC_ALL=C TZ=UTC WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml='
export PATH="$bin:/usr/bin:/bin" WINESERVER="$bin/wineserver"
(
    cd "$bin"
    sha256sum -c <<'PINS'
0f3a7085de3c80201caa35015d70304f88872727e709002b2f73b5537b796c7b  wine
5cd165352a18c7992b10bcf66aa5a0df8d6f00dbe03271f03d4f56dbd84d5673  wineserver
PINS
)
dir=$HOME/b03-wine
mkdir "$dir"
cd "$dir"
export XDG_RUNTIME_DIR=$dir/runtime
mkdir "$XDG_RUNTIME_DIR" a b
for id in writer paint; do
    for copy in a b; do
        x86_64-w64-mingw32-gcc-posix -Wall -Wextra -Werror -O2 -municode \
            -Wl,--no-insert-timestamp -D"${id^^}" "$here/profile.c" -ladvapi32 -o "$copy/$id.exe"
    done
    cmp "a/$id.exe" "b/$id.exe"
    sha256sum "a/$id.exe"
    "$tool" create "$id"
done

# Do not detach a server from the scope of a profile operation.
run() {
    "$tool" with "$1" /bin/bash -eu -c '
        rc=0
        timeout -k 5 150 "$1/wine" "$2" "$3" </dev/null || rc=$?
        timeout -k 5 45 "$1/wineserver" -w || exit 70
        exit "$rc"
    ' _ "$bin" "$dir/a/$2.exe" "$3"
}
run writer writer save
run paint paint save
run writer writer verify
run paint paint verify
# The paint value exists but cannot pass the writer comparison.
rc=0
run paint writer verify || rc=$?
[[ $rc == 5 ]]
"$tool" uninstall writer
[[ ! -e $HOME/.concordnt-apps/writer/active ]]
run paint paint verify
"$tool" restore writer
run writer writer verify
[[ ! -e $HOME/.wine ]]
echo 'wine: writer=ok paint=ok mismatched-value=5 paint-after-removal=ok writer-after-restore=ok'
