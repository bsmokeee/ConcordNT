#!/bin/bash
# SPDX-License-Identifier: MIT
# Disposable private D04 guest only.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8 SOURCE_DATE_EPOCH=0 TZ=UTC
[[ $# == 0 && $UID == 1208 && $HOME == /home/a04 && $(ls /sys/class/net) == lo ]]
for lab in d13 d04 taskbar pins; do grep -qw "concordnt.$lab=1" /proc/cmdline; done
[[ -z ${DISPLAY-}${WAYLAND_DISPLAY-}${XDG_RUNTIME_DIR-}${DBUS_SESSION_BUS_ADDRESS-} && ! -e /dev/dri ]]
cd "$HOME"
here=/lab/tests/d04/taskbar
sha256sum /lab/d03/* "$here"/* /lab/tests/d04/pins/*
mkdir stock winelab
dpkg-deb -x /lab/wine.deb stock
export CONCORDNT_WINE_BIN="$HOME/stock/opt/wine-stable/bin"
"$CONCORDNT_WINE_BIN/wine" --version
export HOME="$HOME/winelab"
mkdir "$HOME/d03"
cd "$HOME/d03"
mkdir runtime
cc=(x86_64-w64-mingw32-gcc-posix -Wall -Wextra -Werror -O2 -municode
    -Wl,--no-insert-timestamp "$here/sample.c" -luser32)
"${cc[@]}" -lmsi -o Orbit.exe
"${cc[@]}" -DSPROUT -lshell32 -o 'Sprout Setup.exe'
cp /lab/d03/orbit.wxs .
wixl -a x64 -o 'Orbit Setup.msi' orbit.wxs
msiinfo export 'Orbit Setup.msi' File | grep -F 'Orbit.exe'
sha256sum Orbit.exe 'Sprout Setup.exe' 'Orbit Setup.msi'
export XDG_RUNTIME_DIR=$PWD/runtime D03_GUEST=isolated
xvfb-run -n 77 -s "-screen 0 1280x800x24 -nolisten tcp" /bin/bash -eu -c '
    for phase in save use; do
        python3 -B -u /lab/tests/d04/pins/check_pins.py "$phase"
    done
'
echo 'D04 pin checks passed'
