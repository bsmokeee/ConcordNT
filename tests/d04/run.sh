#!/bin/bash
# SPDX-License-Identifier: MIT
# Run only in a fresh, disposable D13 guest.
set -euo pipefail
umask 077
[[ $UID == 1208 && $HOME == /home/a04 && $(ls /sys/class/net) == lo ]]
grep -qw 'concordnt.d13=1' /proc/cmdline
grep -qw 'concordnt.d04=1' /proc/cmdline
[[ -z ${DISPLAY-}${WAYLAND_DISPLAY-}${XDG_RUNTIME_DIR-}${DBUS_SESSION_BUS_ADDRESS-} && ! -e /dev/dri ]]
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8 SOURCE_DATE_EPOCH=0 TZ=UTC
cd "$HOME"
sha256sum /lab/d03/* /lab/launch-a05 /lab/console{,.exe} /lab/tests/d13/{dispatch,prepare}.py /lab/tests/d04/*
cmp /usr/libexec/concordnt/explorer-dispatch /lab/tests/d13/dispatch.py
mkdir stock winelab
dpkg-deb -x /lab/wine.deb stock
export CONCORDNT_WINE_BIN="$HOME/stock/opt/wine-stable/bin"
"$CONCORDNT_WINE_BIN/wine" --version
export HOME="$HOME/winelab"
cd "$HOME"
mkdir Trusted runtime
cd Trusted
cp /lab/console 'Console with spaces.elf'
cp /lab/console.exe 'Console with spaces.exe'
# D13 constructs its D03 catalog even for console launches.
cc=(x86_64-w64-mingw32-gcc-posix -Wall -Wextra -Werror -O2 -municode -Wl,--no-insert-timestamp)
"${cc[@]}" /lab/d03/fixture.c -luser32 -lmsi -o Orbit.exe
"${cc[@]}" /lab/d03/fixture.c -luser32 -DSPROUT -lshell32 -o 'Sprout Setup.exe'
cp /lab/d03/orbit.wxs .
wixl -a x64 -o 'Orbit Setup.msi' orbit.wxs
sha256sum *
cd "$HOME"
export XDG_RUNTIME_DIR="$HOME/runtime" XDG_CONFIG_HOME="$HOME/settings" XDG_DATA_HOME="$HOME/data"
export D13_GUEST=isolated D03_GUEST=isolated
[[ $# == 0 ]]
xvfb-run -n 77 -s "-screen 0 1280x720x24 -nolisten tcp" /bin/bash -eu -c '
    [[ $DISPLAY == :77 ]]
    python3 -B /lab/tests/d13/prepare.py prepare
    exec python3 -B -u /lab/tests/d04/check.py
'
