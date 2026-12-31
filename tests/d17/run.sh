#!/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
umask 077
grep -qw 'concordnt.d17=1' /proc/cmdline
[[ $UID == 1208 && $HOME == /home/a04 && $(ls /sys/class/net) == lo ]]
[[ -z ${DISPLAY-}${WAYLAND_DISPLAY-} && ! -e /dev/dri && ! -e $HOME/.concordnt-apps ]]
grep -Eq '^NoNewPrivs:[[:space:]]+1$' /proc/self/status
export LC_ALL=C.UTF-8 SOURCE_DATE_EPOCH=0 TZ=UTC
cd "$HOME"
mkdir native headers fonts notices cache runtime stock rebuild
ln -s /usr/bin/x86_64-linux-gnu-ld.bfd native/ld
ln -s /usr/bin/x86_64-linux-gnu-as native/as
for pkg in /lab/headers/*.deb; do dpkg-deb -x "$pkg" headers; done
lab=/lab/d17
sha256sum "$lab"/*
echo 'be378a571b8f49b4b9146f7d13b31990950d35ee3e0bf1999f554c3ed5670dc0  /lab/cjk.deb' | sha256sum -c -
dpkg-deb -x /lab/cjk.deb cjk
cp /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf fonts/
cp cjk/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc fonts/
cp /usr/share/doc/fonts-dejavu-core/copyright notices/dejavu
cp cjk/usr/share/doc/fonts-noto-cjk/copyright notices/noto
sha256sum -c <<'PINS'
b4c632e3cdf9acc7f28758fb5a323c8524d7fc6660d46904d9b6cbe2809c419c  fonts/DejaVuSans.ttf
b76b0433203017ca80401b2ee0dd69350349871c4b19d504c34dbdd80541690a  fonts/NotoSansCJK-Regular.ttc
63d3ba759d12804c5b31a9d5940d855c1820d1f5999e6b0872eb1c7ff045fbc9  notices/dejavu
849f4ea9c214fa4ac3593b770c699f387534b11ce671264c1b10d85bdcb5997b  notices/noto
PINS
export FONTCONFIG_FILE="$HOME/fonts.conf" XDG_RUNTIME_DIR="$HOME/runtime"
cat > "$FONTCONFIG_FILE" <<'EOF'
<fontconfig>
  <dir>/home/a04/fonts</dir>
  <cachedir>/home/a04/cache</cachedir>
</fontconfig>
EOF
fc-list -f '%{file} %{index} %{family[0]} %{fontversion}\n' | sort
diff -u <(printf '%s\n' "$HOME"/fonts/*) <(fc-list -f '%{file}\n' | sort -u)
dpkg-deb -x /lab/wine.deb stock
export BIN="$HOME/stock/opt/wine-stable/bin"
(
    cd "$BIN"
    sha256sum -c <<'PINS'
0f3a7085de3c80201caa35015d70304f88872727e709002b2f73b5537b796c7b  wine
5cd165352a18c7992b10bcf66aa5a0df8d6f00dbe03271f03d4f56dbd84d5673  wineserver
PINS
)
"$BIN/wine" --version
export WINESERVER="$BIN/wineserver" WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml='
echo "$LC_ALL"
x86_64-linux-gnu-gcc-15 --version | head -1
x86_64-w64-mingw32-gcc-posix --version | head -1
python3 --version
includes=(-isystem "$HOME/headers/usr/lib/x86_64-linux-gnu/glib-2.0/include")
for dir in glib-2.0 pango-1.0 harfbuzz freetype2 cairo; do
    includes+=(-isystem "$HOME/headers/usr/include/$dir")
done
includes+=(-isystem "$HOME/headers/usr/include")
flags=(-std=gnu17 -O2 -Wall -Wextra -Werror -finput-charset=UTF-8 -fexec-charset=UTF-8)
libs=(-l:libpangocairo-1.0.so.0 -l:libpango-1.0.so.0 -l:libpangoft2-1.0.so.0
      -l:libfontconfig.so.1 -l:libglib-2.0.so.0 -l:libgobject-2.0.so.0 -l:libcairo.so.2)
x86_64-linux-gnu-gcc-15 -B"$HOME/native/" "${flags[@]}" "${includes[@]}" -pthread \
    "$lab/native.c" "${libs[@]}" -o text-elf
x86_64-w64-mingw32-gcc-posix "${flags[@]}" -Wl,--no-insert-timestamp \
    "$lab/windows.c" -ldwrite -lgdi32 -luuid -o text.exe
sha256sum text-elf text.exe
x86_64-linux-gnu-readelf -hW text-elf | grep -E 'Class:|Machine:'
x86_64-w64-mingw32-objdump -f text.exe | grep 'file format'
"$lab/app-state" create text
cd rebuild
../text-elf >native.tsv
"$lab/app-state" with text /usr/bin/xvfb-run -a -s '-screen 0 1024x768x24 -dpi 96 -nolisten tcp' \
    /bin/bash "$lab/session.sh"
[[ ! -e $HOME/.wine ]]
python3 -I "$lab/check.py"
sha256sum *.tsv *.gray comparison.png
echo 'D17 checks passed'
