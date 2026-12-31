#!/bin/bash
# SPDX-License-Identifier: MIT
# Only inside a disposable offline B01 guest with a fresh home directory.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C TZ=UTC
bin=${CONCORDNT_WINE_BIN:?absolute path to verified Wine 11.0 bin}
tool=${1:?absolute path to tools/app-state}
[[ $EUID != 0 && $bin == /* && $tool == /* && -x $tool && $HOME == /* ]]
[[ ! -e $HOME/.concordnt-apps && ! -L $HOME/.concordnt-apps ]]
here=$(cd "$(dirname "$0")" && pwd)
mkdir "$HOME/d03"
cd "$HOME/d03"
mkdir runtime
(
    cd "$bin"
    sha256sum -c <<'PINS'
0f3a7085de3c80201caa35015d70304f88872727e709002b2f73b5537b796c7b  wine
5cd165352a18c7992b10bcf66aa5a0df8d6f00dbe03271f03d4f56dbd84d5673  wineserver
PINS
)
cc=(x86_64-w64-mingw32-gcc-posix -Wall -Wextra -Werror -O2 -municode
    -Wl,--no-insert-timestamp "$here/fixture.c" -luser32)
"${cc[@]}" -lmsi -o Orbit.exe
"${cc[@]}" -DSPROUT -lshell32 -o 'Sprout Setup.exe'
cp "$here/orbit.wxs" .
wixl -a x64 -o 'Orbit Setup.msi' orbit.wxs
msiinfo export 'Orbit Setup.msi' File | grep -F 'Orbit.exe'
msiinfo export 'Orbit Setup.msi' Property | grep -F '{A9D84C0A-CC17-40D3-96CF-4B36E37306C9}'
sha256sum Orbit.exe 'Sprout Setup.exe' 'Orbit Setup.msi'
export XDG_RUNTIME_DIR=$PWD/runtime D03_GUEST=isolated
case ${2-check} in
    check) exec python3 -B -u "$here/check.py" "$tool" ;;
    demo) exec python3 -B -u "$here/desktop.py" "$tool" ;;
    *) exit 2 ;;
esac
