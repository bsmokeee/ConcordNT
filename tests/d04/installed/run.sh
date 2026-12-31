#!/bin/bash
# SPDX-License-Identifier: MIT
# Only in a new offline lab with the signed Ubuntu and Wine inputs from B01.
set -euo pipefail
umask 077
[[ $UID == 1208 && $HOME == /home/a04 && $(ls /sys/class/net) == lo ]]
for lab in d13 d04 taskbar installed; do grep -qw "concordnt.$lab=1" /proc/cmdline; done
[[ -z ${DISPLAY-}${WAYLAND_DISPLAY-}${XDG_RUNTIME_DIR-}${DBUS_SESSION_BUS_ADDRESS-} && ! -e /dev/dri ]]
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8 SOURCE_DATE_EPOCH=0 TZ=UTC
cd "$HOME"
sha256sum /lab/tests/d04/{installed,taskbar}/*
sha256sum /lab/d03/* /lab/launch-a05 /lab/console{,.exe} /lab/apps/explorer/* /lab/tests/d13/*
cmp /usr/libexec/concordnt/explorer-dispatch /lab/tests/d13/dispatch.py
driver=/lab/tests/d04/installed/handoff.py
if grep -Fxq 'concordnt.explorer-pair=1' < <(tr ' ' '\n' </proc/cmdline); then
    sha256sum /lab/tests/d04/{shell.py,pins/*.py,native/native.py,commands/*.py}
    sha256sum /lab/prototypes/desktop/start.png
    driver=/lab/tests/d04/installed/paired.py
fi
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
mkdir Trusted runtime d03 d03/runtime
cd Trusted
cp /lab/console 'Console with spaces.elf'
cp /lab/console.exe 'Console with spaces.exe'
cc=(x86_64-w64-mingw32-gcc-posix -Wall -Wextra -Werror -O2 -municode -Wl,--no-insert-timestamp)
"${cc[@]}" /lab/tests/d04/taskbar/sample.c -luser32 -lmsi -o Orbit.exe
"${cc[@]}" /lab/tests/d04/taskbar/sample.c -luser32 -DSPROUT -lshell32 -o 'Sprout Setup.exe'
cp /lab/d03/orbit.wxs .
wixl -a x64 -o 'Orbit Setup.msi' orbit.wxs
msiinfo export 'Orbit Setup.msi' File | grep -F 'Orbit.exe'
msiinfo export 'Orbit Setup.msi' Property | grep -F '{A9D84C0A-CC17-40D3-96CF-4B36E37306C9}'
"${cc[@]}" /lab/tests/d13/document.c -o Reader.exe
x86_64-linux-gnu-gcc-15 -B/home/a04/native/ -std=c17 -Wall -Wextra -Werror -O2 \
    /lab/tests/d13/document.c -o Writer
sha256sum *
cp Orbit.exe 'Orbit Setup.msi' 'Sprout Setup.exe' ../d03/
cd "$HOME"
export XDG_RUNTIME_DIR="$HOME/runtime" XDG_CONFIG_HOME="$HOME/settings" XDG_DATA_HOME="$HOME/data"
export GTK_A11Y=test GDK_BACKEND=x11 GSK_RENDERER=cairo GSETTINGS_BACKEND=memory
export G_DEBUG=fatal-criticals GIO_USE_VFS=local D13_GUEST=isolated D03_GUEST=isolated
xvfb-run -n 77 -s "-screen 0 1280x800x24 -nolisten tcp" /bin/bash -eu -c '
    [[ $DISPLAY == :77 ]]
    python3 -B /lab/tests/d13/prepare.py prepare
    exec python3 -B -u "$1"
' bash "$driver"
echo 'D04 installed handoff passed'
