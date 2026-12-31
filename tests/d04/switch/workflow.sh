# SPDX-License-Identifier: MIT
# Sourced by D01 only in the opt-in switch guest, after direct Linux focus.
swaymsg -r -t get_tree | jq -ec --argjson lin "$lin" --argjson win "$win" '
    [.. | objects | select((.id == $lin or .id == $win) and .visible and
        .shell == "xwayland" and .window > 0 and .pid > 0) | {id,window,pid}]
    | select(length == 2 and (map(.id) | unique | length) == 2 and
             (map(.window) | unique | length) == 2)' > pair.json
swaymsg -q 'bindsym --no-repeat Mod1+Tab exec /bin/bash /lab/d04/switch/flip.sh'

# Require an actual focus edge on each peer since the preceding key.
edge() {
    awk -v after="$2" -v want="$3" 'NR>after {sub(/\r$/, "")}
        NR>after && /^(in|out)$/ {last=$1} END {exit last!=want}' "$1"
}
handoff() {
    local before_out before_in
    before_out=$(wc -l < "$1")
    before_in=$(wc -l < "$2")
    advance
    until_ready grep -Fxq "$3" switch.log
    until_ready focused "$3"
    until_ready edge "$1" "$before_out" out
    until_ready edge "$2" "$before_in" in
    cat current >> focus.log
}
until_ready edge linux.log 0 in
until_ready edge windows.raw 0 out
key F1 sent linux.log
until_ready paste from-linux
handoff linux.log windows.raw "$win"
key F1 read windows.raw
sleep .7
key F2 sent windows.raw
handoff windows.raw linux.log "$lin"
until_ready grep -Fxq lost linux.log
until_ready paste from-windows
key F2 read linux.log

swaymsg -q "[con_id=$win] kill"
wait "$pe"
swaymsg -r -t get_tree | jq -e --argjson win "$win" '
    [.. | objects | select(.id == $win)] == []'
advance
until_ready grep -Fxq alone switch.log
diff -u <(printf '%s\n' "$win" "$lin" alone) switch.log
focused "$lin"
edge linux.log 0 in
swaymsg -q 'unbindsym Mod1+Tab'
