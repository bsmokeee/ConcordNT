#!/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
[[ $UID == 1208 && $HOME == /home/a04 && $(ls /sys/class/net) == lo ]]
grep -qw 'concordnt.d12=1' /proc/cmdline
[[ -z ${DISPLAY-}${WAYLAND_DISPLAY-}${SWAYSOCK-}${XDG_RUNTIME_DIR-}${DBUS_SESSION_BUS_ADDRESS-} && ! -e /dev/dri ]]
umask 077
export LC_ALL=C.UTF-8 SOURCE_DATE_EPOCH=0 TZ=UTC
cd "$HOME"
sha256sum /lab/tests/d12/*
D12_FIXTURES=1 bash /lab/tests/d11/run.sh
export XDG_RUNTIME_DIR="$HOME/session" XDG_CONFIG_HOME="$HOME/settings" XDG_DATA_HOME="$HOME/data"
export WLR_BACKENDS=headless WLR_HEADLESS_OUTPUTS=1 WLR_RENDERER=pixman GDK_BACKEND=wayland
export GSK_RENDERER=cairo GSETTINGS_BACKEND=memory GTK_A11Y=test G_DEBUG=fatal-criticals GIO_USE_VFS=local
export PATH="$HOME/bin:$PATH"
mkdir "$XDG_RUNTIME_DIR" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME" "$XDG_DATA_HOME/applications" bin
mkdir browser/{Media,Denied,"Work Ω"} browser-other
touch "browser/Work Ω/File #1 Ω.txt" "browser/Work Ω/File #1 Ω.txt.bak"
chmod 000 browser/Denied
cat > settings/user-dirs.dirs <<'EOF'
XDG_DOWNLOAD_DIR="$HOME/browser/Work Ω"
XDG_PICTURES_DIR="$HOME/browser-other"
EOF
ln -s "$HOME/build/desktop-ui" bin/concord-explorer
cp /lab/apps/explorer/org.concordnt.Explorer.desktop data/applications/
cat > data/applications/original.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=Original
Exec=/bin/true %u
MimeType=inode/directory;
EOF
cat > settings/mimeapps.list <<'EOF'
[Default Applications]
inode/directory=original.desktop;
[Added Associations]
inode/directory=original.desktop;org.concordnt.Explorer.desktop;
EOF
sha256sum settings/* data/applications/* >choices.sha256
cd rebuild

dbus-daemon --session --fork --print-address=1 --print-pid=3 >bus.address 3>bus.pid
read -r DBUS_SESSION_BUS_ADDRESS <bus.address
export DBUS_SESSION_BUS_ADDRESS
read -r bus <bus.pid
sway -c "$PWD/config" >desktop-sway.log 2>&1 &
wm=$!
trap 'kill "$wm" "$bus" 2>/dev/null || true' EXIT
await_line() {
    for ((i=0;i<180;i++)); do
        if grep -Fxq "$2" "$1"; then return; fi
        sleep .1
    done
    tail -n 15 "$1"
    exit 1
}
for ((i=0;i<120;i++)); do
    if [[ -s $XDG_RUNTIME_DIR/env ]]; then break; fi
    sleep .1
done
read -r WAYLAND_DISPLAY SWAYSOCK <"$XDG_RUNTIME_DIR/env"
export WAYLAND_DISPLAY SWAYSOCK
[[ -S $XDG_RUNTIME_DIR/$WAYLAND_DISPLAY && -S $SWAYSOCK ]]
wtype -k Shift_L -s 240000 &
seat=$!
trap 'kill "$seat" "$wm" "$bus" 2>/dev/null || true' EXIT
D12_MIME=1 "$HOME/build/choice" >choice.log 2>&1
await_line choice.log 'PASS desktop entry opens Work Ω'
cat choice.log

service=org.freedesktop.FileManager1
uri=file:///home/a04/browser
call() {
    dbus-send --session --dest="$service" --print-reply --reply-timeout=16000 \
        /org/freedesktop/FileManager1 "$service.$1" "array:string:$2" string:
}
refuse() {
    if call "$@" >reply.log 2>&1; then echo "Unexpected acceptance $1"; exit 1; fi
    grep -Eq 'org.freedesktop.DBus.Error.(Failed|NotSupported)' reply.log
    echo "REFUSED $1 $2"
}
# Check the production monitor on the isolated seat. Inspect no host devices.
"$HOME/build/explorer" --file-manager "$HOME/browser" >native.log 2>&1 &
pid=$!
for ((i=0;i<120;i++)); do
    if dbus-send --session --print-reply --dest=org.freedesktop.DBus /org/freedesktop/DBus \
        org.freedesktop.DBus.NameHasOwner "string:$service" | grep -q 'boolean true'; then break; fi
    sleep .1
done
call ShowFolders "$uri/Media" >reply.log
wtype -s 360 -M ctrl -k w -m ctrl
wait "$pid"
echo 'PASS native backend opens Media'
"$HOME/build/desktop-ui" --file-manager "$HOME/browser" >desktop.log 2>&1 &
pid=$!
await_line desktop.log 'KEY mount'
wtype -s 300 -k Return
await_line desktop.log 'PASS places, keyboard mount and removal'
if "$HOME/build/explorer" --file-manager "$HOME/browser" >conflict.log 2>&1; then exit 1; fi
grep -Fxq 'Cannot open the desktop scope or own the session file manager.' conflict.log
echo 'PASS provider conflict'
refuse ShowFolders "$uri/Media,$uri/Documents"
refuse ShowFolders "$HOME/browser"
refuse ShowFolders 'smb://example.invalid/share'
refuse ShowFolders 'file://example.invalid/home/a04/browser'
refuse ShowFolders "$uri-other"
refuse ShowFolders "$uri/%2e%2e/browser-other"
refuse ShowFolders "$uri/Link"
refuse ShowItems "$uri/Documents/.hidden"
refuse ShowItems "$uri/Documents/unknown"
call ShowFolders "$uri/Work%20%CE%A9" >reply.log
await_line desktop.log 'PASS folder opened'
file="$uri/Work%20%CE%A9/File%20%231%20%CE%A9.txt"
call ShowItems "$file" >reply.log
await_line desktop.log 'PASS exact selection'
call ShowItemProperties "$file" >reply.log
await_line desktop.log 'KEY escape'
wtype -s 320 -k Escape
await_line desktop.log 'PASS properties dismissed'
refuse ShowFolders "$uri/Denied"
await_line desktop.log 'PASS permission error visible'
call ShowFolders "$uri/Media" >reply.log
await_line desktop.log 'PASS usable after refusals'
wtype -s 240 -M ctrl -k w -m ctrl
wait "$pid"
if grep -Ei 'WARNING|CRITICAL|ERROR \*\*' choice.log native.log conflict.log desktop.log; then exit 1; fi
cat desktop.log
cd "$HOME"
sha256sum -c choices.sha256
echo 'D12 checks passed'
