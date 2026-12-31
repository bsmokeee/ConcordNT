#!/bin/bash
# SPDX-License-Identifier: MIT
# Only in a disposable, offline B01 guest with the D03 tools.
set -euo pipefail
umask 077
grep -qw 'concordnt.g03=1' /proc/cmdline
[[ $UID == 1208 && $HOME == /home/a04/winelab && $(ls /sys/class/net) == lo ]]
[[ ! -e $HOME/.concordnt-apps && ! -e /dev/dri && $DISPLAY == :* ]]
grep -Eq '^NoNewPrivs:[[:space:]]+1$' /proc/self/status
export LC_ALL=C.UTF-8 TZ=UTC WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml='
bin=${CONCORDNT_WINE_BIN:?}
tool=/lab/g03/app-state
export WINESERVER="$bin/wineserver" XDG_RUNTIME_DIR="$HOME/runtime"
cd "$HOME"
mkdir native runtime
ln -s /usr/bin/x86_64-linux-gnu-ld.bfd native/ld
ln -s /usr/bin/x86_64-linux-gnu-as native/as
(
    cd "$bin"
    sha256sum -c <<'PINS'
0f3a7085de3c80201caa35015d70304f88872727e709002b2f73b5537b796c7b  wine
5cd165352a18c7992b10bcf66aa5a0df8d6f00dbe03271f03d4f56dbd84d5673  wineserver
PINS
)
flags=(-Wall -Wextra -Werror -std=c17 -O2 /lab/g03/reader.c)
x86_64-linux-gnu-gcc-15 -B"$HOME/native/" "${flags[@]}" -o reader
x86_64-w64-mingw32-gcc-posix "${flags[@]}" -Wl,--no-insert-timestamp -o reader.exe
sha256sum reader reader.exe
"$tool" create native-reader
"$tool" create windows-reader
python3 -I -u /lab/g03/scenario.py
for revision in 1 2; do
    cd "$HOME/Recovered/Copy$revision"
    "$tool" with native-reader "$HOME/reader" "$revision"
    # Hold the per-app lock until the private Wine server also exits.
    "$tool" with windows-reader /bin/bash -eu -c '
        rc=0
        timeout -k 5 150 "$1/wine" "$HOME/reader.exe" "$2" </dev/null || rc=$?
        timeout -k 5 45 "$1/wineserver" -w || exit 70
        exit "$rc"
    ' _ "$bin" "$revision"
done
[[ ! -e $HOME/.wine ]]
cd "$HOME"
sha256sum -c live.sha256
echo 'G03 checks passed'
