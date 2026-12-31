#!/bin/bash
# SPDX-License-Identifier: MIT
# Compile into the current empty output directory. The normal build uses pkg-config.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
compiler=${CC:-cc}
flags=(-std=c17 -Wall -Wextra -Werror -O2 -fPIE -pie -Wl,-z,relro,-z,now)
if [[ -n ${D09_HEADERS-} ]]; then
    # Private lab with versioned A04 tools and extracted development headers.
    compiler=x86_64-linux-gnu-gcc-15
    flags+=("-B$HOME/native/" -pthread)
    os=$D09_HEADERS/usr/lib/x86_64-linux-gnu
    for dir in gtk-4.0 glib-2.0 cairo pango-1.0 graphene-1.0 gdk-pixbuf-2.0 harfbuzz freetype2 libpng16 fribidi pixman-1; do
        flags+=(-isystem "$D09_HEADERS/usr/include/$dir")
    done
    flags+=(-isystem "$os/glib-2.0/include" -isystem "$os/graphene-1.0/include" -isystem "$D09_HEADERS/usr/include")
    libs=(-l:libgtk-4.so.1 -l:libgio-2.0.so.0 -l:libgobject-2.0.so.0 -l:libglib-2.0.so.0 -l:libcairo.so.2)
else
    pkg-config --atleast-version=4.12 gtk4
    read -ra flags_extra <<<"$(pkg-config --cflags gtk4)"
    flags+=("${flags_extra[@]}")
    read -ra libs <<<"$(pkg-config --libs gtk4)"
fi
# Embed only the application stylesheet. Never load styles from a browsed directory.
{
    echo 'static const unsigned char stylesheet[] = {'
    od -An -tu1 -v "$src/explorer.css" | awk '{for(i=1;i<=NF;i++) printf "%s,", $i; print ""}'
    echo '0};'
} >style.h
common=("$src"/{main,scan,pane,actions,window,desktop,open}.c)
files=("${common[@]}" "$src/media.c")
"$compiler" "${flags[@]}" -I. "${files[@]}" "${libs[@]}" -o explorer
if [[ ${D09_FIXTURES-} == 1 ]]; then
    "$compiler" "${flags[@]}" -I. -I"$src/../../tests/d09" -DEXPLORER_LAB "${files[@]}" "${libs[@]}" -o drive
fi
if [[ ${D11_FIXTURES-} == 1 ]]; then
    lab="$src/../../tests/d11"
    "$compiler" "${flags[@]}" -I. -I"$lab" -DEXPLORER_LAB "${files[@]}" "${libs[@]}" -o search-ui
    "$compiler" "${flags[@]}" -I"$src" -DEXPLORER_LAB "$src/scan.c" "$lab/fixture.c" -l:libglib-2.0.so.0 -o search-check
fi
if [[ ${D12_FIXTURES-} == 1 ]]; then
    lab="$src/../../tests/d12"
    "$compiler" "${flags[@]}" -I. -I"$lab" -DEXPLORER_LAB "${common[@]}" "${libs[@]}" -o desktop-ui
    "$compiler" "${flags[@]}" "$lab/choice.c" "${libs[@]}" -o choice
fi
if [[ ${D13_FIXTURES-} == 1 ]]; then
    lab="$src/../../tests/d13"
    "$compiler" "${flags[@]}" -I. -I"$lab" -DEXPLORER_LAB "${files[@]}" "${libs[@]}" -l:libXtst.so.6 -l:libX11.so.6 -o launch-ui
fi
