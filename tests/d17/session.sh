#!/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
grep -qw 'concordnt.d17=1' /proc/cmdline
[[ $UID == 1208 && $HOME == /home/a04 && $PWD == "$HOME/rebuild" ]]
[[ $WINEPREFIX == "$HOME/.concordnt-apps/text/active/prefix" && $DISPLAY == :* ]]
rc=0
"$BIN/wine" "$HOME/text.exe" >windows.tsv || rc=$?
timeout -k 5 45 "$WINESERVER" -w || exit 70
exit "$rc"
