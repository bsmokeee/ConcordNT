#!/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
umask 077
grep -qw 'concordnt.d20=1' /proc/cmdline
[[ $UID == 1208 && $HOME == /home/a04/winelab && $(ls /sys/class/net) == lo ]]
[[ ! -e $HOME/.concordnt-apps && ! -e /dev/dri && $DISPLAY == :* ]]
grep -Eq '^NoNewPrivs:[[:space:]]+1$' /proc/self/status
export LC_ALL=C.UTF-8 TZ=UTC WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml='
bin=${CONCORDNT_WINE_BIN:?}
tool=/lab/d20/app-state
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
flags=(-Wall -Wextra -Werror -O2)
native=(x86_64-linux-gnu-gcc-15 -B"$HOME/native/" -std=gnu17)
"${native[@]}" "${flags[@]}" /lab/d20/work.c -o game
"${native[@]}" "${flags[@]}" -fPIC -shared /lab/d20/reference.c -o reference.so
x86_64-w64-mingw32-gcc-posix "${flags[@]}" -Wl,--no-insert-timestamp /lab/d20/work.c -o editor.exe
sha256sum game editor.exe reference.so
"$tool" create game
"$tool" create editor
# Save the native config path, then hold both locks through server exit.
"$tool" with game /bin/bash -eu -c '
    export GAME_CONFIG=$XDG_CONFIG_HOME
    exec "$1" with editor /bin/bash /lab/d20/session.sh
' _ "$tool"
[[ ! -e $HOME/.wine ]]
echo 'D20 checks passed'
