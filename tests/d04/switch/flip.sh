#!/bin/bash
# SPDX-License-Identifier: MIT
# One private Sway binding for the two original, trusted D01 fixtures.
set -euo pipefail
[[ $UID == 1208 && $HOME == /home/a04 && $WLR_BACKENDS == headless &&
   $XDG_RUNTIME_DIR == /home/a04/desktop && $SWAYSOCK == "$XDG_RUNTIME_DIR"/* &&
   -S $SWAYSOCK && $(ls /sys/class/net) == lo ]]
grep -Fxq 'concordnt.switch=1' < <(tr ' ' '\n' </proc/cmdline)
cd "$HOME/rebuild"

# Compare both identities in one snapshot. A retired peer is a no-op.
# A different focus owner, hidden target or changed identity is a failed test.
target=$(swaymsg -r -t get_tree | jq -er --slurpfile pair pair.json '
    $pair[0] as $expected |
    [.. | objects | select(.id == $expected[0].id or .id == $expected[1].id)] as $nodes |
    [$nodes[] | select(.focused)] | select(length == 1) | .[0].id as $from |
    [$nodes[] | select(.visible and .shell == "xwayland") | {id,window,pid}] as $live |
    select(($live | length) == ($nodes | length) and ($live - $expected) == []) |
    if ($live | length) == 1 then "alone"
    else $live[] | select(.id != $from) | .id end')
if [[ $target != alone ]]; then
    [[ $target =~ ^[1-9][0-9]*$ ]]
    swaymsg -q "[con_id=$target] focus"
fi
echo "$target" >> switch.log
