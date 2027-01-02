#!/bin/bash
# SPDX-License-Identifier: MIT
# Disposable private D04 guest only.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8 SOURCE_DATE_EPOCH=0 TZ=UTC
[[ $# == 0 && $UID == 1208 && $HOME == /home/a04 && $(ls /sys/class/net) == lo ]]
for lab in d13 d04 taskbar pins native commands; do grep -qw "concordnt.$lab=1" /proc/cmdline; done
[[ -z ${DISPLAY-}${WAYLAND_DISPLAY-}${XDG_RUNTIME_DIR-}${DBUS_SESSION_BUS_ADDRESS-} && ! -e /dev/dri ]]
cd "$HOME"
here=/lab/tests/d04/taskbar
sha256sum /lab/tests/d04/commands/* /lab/tests/d04/shell.py /lab/tests/d13/dispatch.py
sha256sum /lab/d03/* "$here"/* /lab/tests/d04/{pins,native}/*
if grep -Fxq 'concordnt.start-emblem=1' < <(tr ' ' '\n' </proc/cmdline); then
    grep -Fxq 'concordnt.pair=1' < <(tr ' ' '\n' </proc/cmdline)
    sha256sum /lab/prototypes/desktop/start.png
fi
mkdir stock winelab headers native
dpkg-deb -x /lab/wine.deb stock
export CONCORDNT_WINE_BIN="$HOME/stock/opt/wine-stable/bin"
"$CONCORDNT_WINE_BIN/wine" --version
ln -s /usr/bin/x86_64-linux-gnu-ld.bfd native/ld
ln -s /usr/bin/x86_64-linux-gnu-as native/as
for pkg in /lab/headers/*.deb; do dpkg-deb -x "$pkg" headers; done
inc=$HOME/headers/usr/include
os=$HOME/headers/usr/lib/x86_64-linux-gnu
flags=(-isystem "$os/glib-2.0/include" -isystem "$os/graphene-1.0/include")
for dir in gtk-4.0 glib-2.0 cairo pango-1.0 graphene-1.0 gdk-pixbuf-2.0 harfbuzz freetype2 libpng16 fribidi pixman-1; do
    flags+=(-isystem "$inc/$dir")
done
flags+=(-isystem "$inc")
if grep -Fxq 'concordnt.note=1' < <(tr ' ' '\n' </proc/cmdline); then
    grep -Fxq 'concordnt.pair=1' < <(tr ' ' '\n' </proc/cmdline)
    flags+=(-DD04_NOTE)
fi
activate=()
if grep -Fxq 'concordnt.paired-home=1' < <(tr ' ' '\n' </proc/cmdline); then
    grep -Fxq 'concordnt.note=1' < <(tr ' ' '\n' </proc/cmdline)
    activate=(-DD04_ACTIVATE)
    flags+=("${activate[@]}")
    /bin/bash /lab/tests/d04/home.sh --paired-build
    mkdir "$HOME/winelab/Home marker"
    export PATH="$HOME/build:$PATH"
    export XDG_CONFIG_HOME="$HOME/winelab/settings" XDG_DATA_HOME="$HOME/winelab/data"
fi
export HOME="$HOME/winelab"
mkdir "$HOME/d03"
cd "$HOME/d03"
mkdir runtime
x86_64-linux-gnu-gcc-15 -B/home/a04/native/ -std=c17 -O2 -pthread -Wall -Wextra -Werror \
    -fPIE -pie -Wl,-z,relro,-z,now "${flags[@]}" /lab/tests/d04/native/pebble.c \
    -l:libgtk-4.so.1 -l:libgobject-2.0.so.0 -l:libglib-2.0.so.0 -o Pebble.elf
sha256sum Pebble.elf
cc=(x86_64-w64-mingw32-gcc-posix -Wall -Wextra -Werror -O2 -municode
    -Wl,--no-insert-timestamp "${activate[@]}" "$here/sample.c" -luser32)
"${cc[@]}" -lmsi -o Orbit.exe
garden=()
if grep -Fxq 'concordnt.garden=1' < <(tr ' ' '\n' </proc/cmdline); then
    grep -Fxq 'concordnt.paired-home=1' < <(tr ' ' '\n' </proc/cmdline)
    garden=(-DD04_GARDEN -lcomctl32 -lgdi32)
fi
"${cc[@]}" -DSPROUT -lshell32 "${garden[@]}" -o 'Sprout Setup.exe'
cp /lab/d03/orbit.wxs .
wixl -a x64 -o 'Orbit Setup.msi' orbit.wxs
msiinfo export 'Orbit Setup.msi' File | grep -F 'Orbit.exe'
sha256sum Orbit.exe 'Sprout Setup.exe' 'Orbit Setup.msi'
export XDG_RUNTIME_DIR=$PWD/runtime D03_GUEST=isolated
session() {
    local size=$1
    shift
    GTK_A11Y=test GDK_BACKEND=x11 GSK_RENDERER=cairo GSETTINGS_BACKEND=memory \
        G_DEBUG=fatal-criticals GIO_USE_VFS=local D04_NATIVE=isolated D13_GUEST=isolated \
        xvfb-run -n 77 -e /dev/stderr -s "-screen 0 ${size}x24 -nolisten tcp" python3 -B -u "$@"
    # xvfb-run can return before Xvfb releases the private display number.
    # Never delete a lock or attach to a surviving display.
    for attempt in {1..100}; do
        [[ -e /tmp/.X77-lock || -e /tmp/.X11-unix/X77 ]] || return 0
        sleep .1
    done
    echo "Private display :77 did not retire" >&2
    return 1
}
if grep -Fxq 'concordnt.pair=1' < <(tr ' ' '\n' </proc/cmdline); then
    size=1280x800
    if grep -Fxq 'concordnt.pair-scale=1' < <(tr ' ' '\n' </proc/cmdline); then
        size=1920x1080
    fi
    if grep -Fxq 'concordnt.pair-compact=1' < <(tr ' ' '\n' </proc/cmdline); then
        size=1280x720
    fi
    if grep -Fxq 'concordnt.pair-wide=1' < <(tr ' ' '\n' </proc/cmdline); then
        if [[ $size == 1280x720 ]]; then
            echo "Choose one paired display size" >&2
            exit 2
        fi
        size=1920x1080
    fi
    if (( ${#garden[@]} )); then
        session "$size" /lab/tests/d04/commands/check_pair.py --check-desktop
        echo 'PASS desktop loop private display retired'
    fi
    session "$size" /lab/tests/d04/commands/check_pair.py
    if (( ${#garden[@]} )); then
        session "$size" /lab/tests/d04/commands/check_pair.py --check-client
        echo 'PASS client loop private display retired'
        session "$size" /lab/tests/d04/commands/check_pair.py --check-pointer
        echo 'PASS pointer loop private display retired'
    fi
    echo 'D04 installed pair passed'
    exit 0
fi
if grep -Fxq 'concordnt.command-scale=1' < <(tr ' ' '\n' </proc/cmdline); then
    for size in 1280x720 1920x1080; do
        session "$size" /lab/tests/d04/commands/check_scale.py "$size"
    done
fi
session 1280x800 /lab/tests/d04/commands/check_commands.py
echo 'D04 commands checks passed'
