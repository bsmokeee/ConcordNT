#!/bin/bash
# SPDX-License-Identifier: MIT
# Only inside the isolated, offline E04 guest, under a fresh Xvfb.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C TZ=UTC
[[ $EUID != 0 && ${E04_GUEST-} == isolated && ! -e /dev/dri && ! -e /dev/snd ]]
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
mkdir "$HOME/e04"
cd "$HOME/e04"
mkdir prefix runtime
export WINEPREFIX=$PWD/prefix XDG_RUNTIME_DIR=$PWD/runtime WINESERVER="$bin/wineserver"
export WINEDLLOVERRIDES='mscoree,mshtml=' WINEDEBUG=-all
for name in relay repeat; do
    x86_64-w64-mingw32-gcc-posix -Wall -Wextra -Werror -O2 -Wl,--no-insert-timestamp \
        "$src/relay.c" -o "$name.exe"
done
cmp relay.exe repeat.exe
sha256sum relay.exe
timeout -k 5 180 "$bin/wine" wineboot -i

play() {
    local moves=$1 expected=$2 ending=$3 rc=0
    printf '%s\n' "$moves" >moves.txt
    timeout -k 5 60 "$bin/wine" "$PWD/relay.exe" <moves.txt >raw.txt || rc=$?
    sed 's/\r$//' raw.txt >turns.txt
    printf 'input %s exit %d\n' "$moves" "$rc"
    cat turns.txt
    [[ $rc == "$expected" && $(tail -1 turns.txt) == "$ending" ]]
}
play ENNEES 0 WIN
cat >expected.txt <<'END'
Relay Steps 1.0 | 4x3 | N E S W | 6 turns
Light (1,0) and (2,2), then finish at (3,1). North adds 1 to y.
turn 1 at 0,0 lights 0
turn 2 at 1,0 lights 1
turn 3 at 1,1 lights 1
turn 4 at 1,2 lights 1
turn 5 at 2,2 lights 3
turn 6 at 3,2 lights 3
WIN
END
cmp expected.txt turns.txt
play EEENSN 1 TIMEOUT
play W 2 OUTSIDE
play X 3 INVALID
timeout -k 5 60 "$WINESERVER" -w
echo 'E04 four offline cases passed'
