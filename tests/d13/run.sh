#!/bin/bash
# SPDX-License-Identifier: MIT
# Only in a new offline lab with the signed Ubuntu and Wine inputs from B01.
set -euo pipefail
umask 077
[[ $UID == 1208 && $HOME == /home/a04 && $(ls /sys/class/net) == lo ]]
grep -qw 'concordnt.d13=1' /proc/cmdline
[[ -z ${DISPLAY-}${WAYLAND_DISPLAY-}${XDG_RUNTIME_DIR-}${DBUS_SESSION_BUS_ADDRESS-} && ! -e /dev/dri ]]
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8 SOURCE_DATE_EPOCH=0 TZ=UTC
cd "$HOME"
sha256sum /lab/d03/* /lab/launch-a05 /lab/console{,.exe} /lab/apps/explorer/* /lab/tests/d13/*
cmp /usr/libexec/concordnt/explorer-dispatch /lab/tests/d13/dispatch.py
mkdir stock winelab headers native build
dpkg-deb -x /lab/wine.deb stock
export CONCORDNT_WINE_BIN="$HOME/stock/opt/wine-stable/bin"
"$CONCORDNT_WINE_BIN/wine" --version
ln -s /usr/bin/x86_64-linux-gnu-ld.bfd native/ld
ln -s /usr/bin/x86_64-linux-gnu-as native/as
for pkg in /lab/headers/*.deb; do dpkg-deb -x "$pkg" headers; done
export D09_HEADERS="$HOME/headers" D13_FIXTURES=1
(cd build && bash /lab/apps/explorer/build.sh)
sha256sum build/{explorer,launch-ui}
export HOME="$HOME/winelab"
cd "$HOME"
mkdir Trusted runtime
cd Trusted
cp /lab/console 'Console with spaces.elf'
cp /lab/console.exe 'Console with spaces.exe'
cc=(x86_64-w64-mingw32-gcc-posix -Wall -Wextra -Werror -O2 -municode -Wl,--no-insert-timestamp)
"${cc[@]}" /lab/d03/fixture.c -luser32 -lmsi -o Orbit.exe
"${cc[@]}" /lab/d03/fixture.c -luser32 -DSPROUT -lshell32 -o 'Sprout Setup.exe'
cp /lab/d03/orbit.wxs .
wixl -a x64 -o 'Orbit Setup.msi' orbit.wxs
msiinfo export 'Orbit Setup.msi' File | grep -F 'Orbit.exe'
msiinfo export 'Orbit Setup.msi' Property | grep -F '{A9D84C0A-CC17-40D3-96CF-4B36E37306C9}'
"${cc[@]}" /lab/tests/d13/document.c -o Reader.exe
x86_64-linux-gnu-gcc-15 -B/home/a04/native/ -std=c17 -Wall -Wextra -Werror -O2 \
    /lab/tests/d13/document.c -o Writer
sha256sum *
cd "$HOME"
export XDG_RUNTIME_DIR="$HOME/runtime" XDG_CONFIG_HOME="$HOME/settings" XDG_DATA_HOME="$HOME/data"
export GTK_A11Y=test GDK_BACKEND=x11 GSK_RENDERER=cairo GSETTINGS_BACKEND=memory
export G_DEBUG=fatal-criticals GIO_USE_VFS=local D13_GUEST=isolated D03_GUEST=isolated
xvfb-run -n 77 -s "-screen 0 1280x800x24 -nolisten tcp" /bin/bash -eu -c '
    [[ $DISPLAY == :77 ]]
    python3 -B /lab/tests/d13/prepare.py prepare
    if /home/a04/build/explorer --applications "$HOME/Trusted"; then exit 1; fi
    /home/a04/build/launch-ui --applications "$HOME/Files"
    python3 -B /lab/tests/d13/prepare.py check
'
echo 'D13 checks passed'
