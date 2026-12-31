#!/bin/bash
# SPDX-License-Identifier: MIT
# Only in a fresh D04 lab, in place of the console trial.
set -euo pipefail
umask 077
[[ $UID == 1208 && $HOME == /home/a04 && $(ls /sys/class/net) == lo ]]
grep -qw 'concordnt.d13=1' /proc/cmdline
grep -qw 'concordnt.d04=1' /proc/cmdline
[[ -z ${DISPLAY-}${WAYLAND_DISPLAY-}${XDG_RUNTIME_DIR-}${DBUS_SESSION_BUS_ADDRESS-} && ! -e /dev/dri ]]
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8 SOURCE_DATE_EPOCH=0 TZ=UTC
cd "$HOME"
lab=/lab/tests/d04
src=/lab/apps/explorer
if [[ $# == 1 && $1 == --paired-build ]]; then
    grep -Fxq 'concordnt.paired-home=1' < <(tr ' ' '\n' </proc/cmdline)
    sha256sum "$lab"/{home.sh,home.c,home.py,drive.h} "$src"/*
    mkdir build
else
    [[ $# == 0 ]]
    sha256sum "$lab"/* "$src"/* /lab/tests/d13/dispatch.py /lab/d03/catalog.py
    mkdir headers native build winelab
    ln -s /usr/bin/x86_64-linux-gnu-ld.bfd native/ld
    ln -s /usr/bin/x86_64-linux-gnu-as native/as
    for pkg in /lab/headers/*.deb; do dpkg-deb -x "$pkg" headers; done
fi
cd build

# Match the D09 private headers and embedded stylesheet. Only the lab driver differs.
cc=(x86_64-linux-gnu-gcc-15 -B"$HOME/native/" -std=c17 -Wall -Wextra -Werror -O2
    -fPIE -pie -Wl,-z,relro,-z,now -pthread)
inc="$HOME/headers/usr/include"
arch="$HOME/headers/usr/lib/x86_64-linux-gnu"
for dir in gtk-4.0 glib-2.0 cairo pango-1.0 graphene-1.0 gdk-pixbuf-2.0 harfbuzz freetype2 libpng16 fribidi pixman-1; do
    cc+=(-isystem "$inc/$dir")
done
cc+=(-isystem "$arch/glib-2.0/include" -isystem "$arch/graphene-1.0/include" -isystem "$inc")
gio=(-l:libgio-2.0.so.0 -l:libgobject-2.0.so.0 -l:libglib-2.0.so.0)
"${cc[@]}" "$lab/home.c" "${gio[@]}" -o open-home
{
    echo 'static const unsigned char stylesheet[] = {'
    od -An -tu1 -v "$src/explorer.css" | awk '{for(i=1;i<=NF;i++) printf "%s,", $i; print ""}'
    echo '0};'
} >style.h
"${cc[@]}" -I. -I"$lab" -DEXPLORER_LAB "$src"/{main,scan,pane,actions,window,desktop,open,media}.c \
    -l:libgtk-4.so.1 "${gio[@]}" -l:libcairo.so.2 -o concord-explorer
sha256sum open-home concord-explorer
if [[ $# == 1 ]]; then exit 0; fi
export PATH="$PWD:$PATH" HOME="$HOME/winelab"
cd "$HOME"
mkdir runtime "Home marker"
export XDG_RUNTIME_DIR="$HOME/runtime" XDG_CONFIG_HOME="$HOME/settings" XDG_DATA_HOME="$HOME/data"
export GTK_A11Y=test GDK_BACKEND=x11 GSK_RENDERER=cairo GSETTINGS_BACKEND=memory
export G_DEBUG=fatal-criticals GIO_USE_VFS=local D13_GUEST=isolated
xvfb-run -n 77 -s "-screen 0 1280x800x24 -nolisten tcp" python3 -B -u "$lab/check_home.py"
