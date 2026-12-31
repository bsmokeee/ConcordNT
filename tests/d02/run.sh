#!/bin/bash
# SPDX-License-Identifier: MIT
# Private offline guest with no physical audio devices. Synthetic data only.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C TZ=UTC

if [[ ${1-} != --allow-virtual-playback || ${2-} != --allow-virtual-monitor || $# != 2 ]]; then
    echo 'D02 permission refused before starting the lab' >&2
    exit 77
fi
[[ $EUID != 0 && ${D02_GUEST-} == isolated && ! -e /dev/snd && ! -e /dev/dsp ]]
[[ $HOME == /* && -O $HOME && ! -L $HOME ]]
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
mkdir "$HOME/d02"
cd "$HOME/d02"
mkdir runtime prefix config config/pipewire config/pipewire/pipewire.conf.d
export XDG_RUNTIME_DIR=$PWD/runtime XDG_CONFIG_HOME=$PWD/config WINEPREFIX=$PWD/prefix
export WINESERVER="$bin/wineserver" WINEDLLOVERRIDES="mscoree,mshtml=" WINEDEBUG=-all
export PULSE_SERVER="unix:$XDG_RUNTIME_DIR/pulse/native"
cat >config/pipewire/pipewire.conf.d/lab.conf <<'EOF'
context.properties = {
    default.clock.rate = 48000
    default.clock.quantum = 2048
    default.clock.min-quantum = 2048
}
EOF

for build in first second; do
    x86_64-w64-mingw32-gcc-posix -Wall -Wextra -Werror -O2 -Wl,--no-insert-timestamp \
        "$src/loop.c" -lwinmm -lm -o "$build.exe"
done
cmp first.exe second.exe
sha256sum first.exe

# All children run on the fresh guest session bus. Stop only our own jobs.
children=()
cleanup() {
    for pid in "${children[@]}"; do kill "$pid" 2>/dev/null || true; done
    for pid in "${children[@]}"; do wait "$pid" || true; done
}
trap cleanup EXIT
pipewire >server.log 2>&1 &
children+=("$!")
for _ in {1..100}; do
    [[ -S $XDG_RUNTIME_DIR/pipewire-0 ]] && break
    sleep 0.1
done
[[ -S $XDG_RUNTIME_DIR/pipewire-0 ]] || { tail server.log; exit 1; }
wireplumber >session.log 2>&1 &
children+=("$!")
pipewire-pulse >pulse.log 2>&1 &
children+=("$!")
for _ in {1..100}; do
    [[ -S $XDG_RUNTIME_DIR/pulse/native ]] && break
    sleep 0.1
done
pactl info | grep '^Server Name: .*PipeWire' || { tail pulse.log; exit 1; }
module=$(pactl load-module module-null-sink sink_name=D02Loop \
    sink_properties=device.description=D02Loop rate=48000 channels=2)
[[ $module =~ ^[0-9]+$ ]]
# The automatic dummy output can take a moment to retire.
private_graph() {
    [[ $(pactl list short sinks | cut -f2) == D02Loop &&
       $(pactl list short sources | cut -f2) == D02Loop.monitor ]]
}
for _ in {1..60}; do
    private_graph && break
    sleep 0.1
done
private_graph || { tail session.log; exit 1; }
export PULSE_SINK=D02Loop PULSE_SOURCE=D02Loop.monitor
timeout -k 5 180 "$bin/wine" wineboot -i
timeout -k 5 45 "$WINESERVER" -w

run() {
    private_graph
    local status=0
    D02_ALLOW=private-monitor-only timeout -k 5 120 "$bin/wine" "$PWD/first.exe" "$1" || status=$?
    timeout -k 5 45 "$WINESERVER" -w
    echo "$1 exit $status"
    [[ $status == "$2" ]]
}
run missing 66
run loop 0
private_graph
pactl unload-module "$module"
echo 'D02 virtual audio passed'
