#!/bin/bash
# SPDX-License-Identifier: MIT
# Private offline guest with no physical audio devices. Synthetic data only.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C TZ=UTC

if [[ ${1-} != --allow-virtual-playback || ${2-} != --allow-virtual-monitor || $# != 2 ]]; then
    echo 'E10 permission refused before starting the lab' >&2
    exit 77
fi
[[ $EUID != 0 && ${E10_GUEST-} == isolated && ! -e /dev/snd && ! -e /dev/dsp ]]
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
mkdir "$HOME/e10"
cd "$HOME/e10"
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
        "$src/mix.c" -lxaudio2_9 -ldsound -lwinmm -lole32 -luuid -lm -o "$build.exe"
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
# Both monitors are private synthetic endpoints. Open by name only.
modules=()
for suffix in A B; do
    id=$(pactl load-module module-null-sink "sink_name=E10$suffix" \
        "sink_properties=device.description=E10$suffix" rate=48000 channels=2)
    [[ $id =~ ^[0-9]+$ ]]
    modules+=("$id")
done
private_graph() {
    [[ $(pactl list short sinks | cut -f2 | sort) == $'E10A\nE10B' &&
       $(pactl list short sources | cut -f2 | sort) == $'E10A.monitor\nE10B.monitor' ]]
}
for _ in {1..60}; do
    private_graph && break
    sleep 0.1
done
private_graph || { tail session.log; exit 1; }
export PULSE_SINK=E10A PULSE_SOURCE=E10A.monitor
timeout -k 5 180 "$bin/wine" wineboot -i
timeout -k 5 45 "$WINESERVER" -w

# Close between changes. Check both the selected and the unused monitor.
run() {
    local api=$1 endpoint=$2 status=0
    private_graph
    export PULSE_SINK="E10$endpoint" PULSE_SOURCE="E10$endpoint.monitor"
    pactl set-default-sink "$PULSE_SINK"
    [[ $(pactl get-default-sink) == "$PULSE_SINK" ]]
    echo "$api on $PULSE_SINK"
    E10_ALLOW=private-monitors-only WINEDEBUG=-all,+loaddll \
        timeout -k 5 100 "$bin/wine" "$PWD/first.exe" "$api" "$endpoint" \
        2>"$api$endpoint.log" || status=$?
    timeout -k 5 45 "$WINESERVER" -w
    if (( status != 0 )); then
        tail -10 "$api$endpoint.log"
        return 1
    fi
    grep -Ei "loaddll:build_module Loaded .*$api\\.dll.*: builtin" "$api$endpoint.log"
    grep -Ei 'loaddll:build_module Loaded .*winepulse\.drv.*: builtin' "$api$endpoint.log"
    private_graph
}
run xaudio2_9 A
run xaudio2_9 B
run dsound A
for id in "${modules[@]}"; do pactl unload-module "$id"; done
echo 'E10 virtual audio checks passed'
