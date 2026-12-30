#!/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
export LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=0
src=$(cd "$(dirname "$0")" && pwd)
cc=x86_64-w64-mingw32-gcc-posix
dump=x86_64-w64-mingw32-objdump
flags=(-std=c17 -Wall -Wextra -Werror -O2 -Wl,--no-insert-timestamp,--dynamicbase,--image-base,0x180000000)
mkdir -- "${1:?new output directory}"
cd "$1"
"$cc" --version
"$cc" "${flags[@]}" -shared "$src/peer.c" -o b02-peer.dll -Wl,--out-implib,peer.a
"$cc" "${flags[@]}" "$src/probe.c" peer.a -o b02.exe
for file in b02.exe b02-peer.dll; do
    "$dump" -p "$file" >"$file.txt"
    grep -Eq '^ImageBase[[:space:]]+0*180000000$' "$file.txt"
    grep -q 'DIR64' "$file.txt"
done
grep -Fq 'DLL Name: b02-peer.dll' b02.exe.txt
sha256sum b02.exe b02-peer.dll > pair.sha256
cat pair.sha256
