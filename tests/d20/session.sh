#!/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
grep -qw 'concordnt.d20=1' /proc/cmdline
[[ $GAME_CONFIG == "$HOME/.concordnt-apps/game/active/config" ]]
[[ $WINEPREFIX == "$HOME/.concordnt-apps/editor/active/prefix" ]]
rc=0
python3 -I -u /lab/d20/check.py || rc=$?
timeout -k 5 45 "$WINESERVER" -w || exit 70
exit "$rc"
