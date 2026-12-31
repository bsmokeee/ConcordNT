#!/bin/bash
# SPDX-License-Identifier: MIT
# Disposable A04 guest only. The launcher supplies an empty environment and fresh HOME.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=1770000000
[[ $EUID == 1208 && $HOME == /home/a04 && ${D08_GUEST-} == isolated ]]
[[ -z ${DISPLAY-} && -z ${WAYLAND_DISPLAY-} && ! -e /dev/dri ]]
[[ $(ls -1 /sys/class/net) == lo ]]
cd /lab/d08
sha256sum -c <<'PINS'
266d97cbc8abac7a1d39c67e2a0b95748afeca6b30a41524f6fc0c521ef40d11  filediff.rs
38d886dd688e01bb99f248997323abeac0643f801de267d841d019d1b9741179  LICENSE
PINS
sha256sum browse.rs run.sh
mkdir "$HOME/compiler"
for deb in /lab/rust/*.deb; do
    dpkg-deb -x "$deb" "$HOME/compiler"
done
compile() {
    local root="$HOME/compiler/usr"
    LD_LIBRARY_PATH="$root/lib/x86_64-linux-gnu:$root/lib/rust-1.97/lib" \
        "$root/lib/rust-1.97/bin/rustc" --sysroot "$root/lib/rust-1.97" "$@"
}
compile -vV
compile --version | grep -E '^rustc 1\.97\.1[ (]'
cd "$HOME"
mkdir d08
cd d08
base=$PWD
mkdir dispatch
ln -s /usr/bin/x86_64-linux-gnu-ld dispatch/ld
for folder in first second; do
    mkdir "$folder"
    (
        cd "$folder"
        flags=(--edition=2024 --remap-path-prefix="$PWD=/build/d08" -C linker=x86_64-linux-gnu-gcc-15 -C "link-arg=-B$base/dispatch/"
               -C opt-level=1 -C codegen-units=1 -C debuginfo=0 -C strip=symbols)
        compile "${flags[@]}" --crate-type rlib /lab/d08/filediff.rs -o libfilediff.rlib
        compile "${flags[@]}" -D warnings /lab/d08/browse.rs -o independent
        compile "${flags[@]}" -D warnings /lab/d08/browse.rs -o adapter \
            --cfg with_rustyfiles --extern filediff=libfilediff.rlib
        cp /lab/d08/LICENSE .
    )
done
for artifact in libfilediff.rlib adapter independent; do
    sha256sum "second/$artifact"
    cmp "first/$artifact" "second/$artifact"
    sha256sum "first/$artifact"
    wc -c "first/$artifact"
done

for name in independent adapter; do
    exe="$base/first/$name"
    x86_64-linux-gnu-readelf -hW "$exe" >"$name.header"
    grep -E 'Class:.*ELF64' "$name.header"
    grep -E 'Machine:.*X86-64' "$name.header"
    x86_64-linux-gnu-readelf -lW "$exe" | grep -F '[Requesting program interpreter: /lib64/ld-linux-x86-64.so.2]'
    x86_64-linux-gnu-readelf -dW "$exe" | grep NEEDED | tee "$name.needed"
    sed -n 's/.*Shared library: \[\(.*\)\]/\1/p' "$name.needed" | sort >"$name.libs"
    printf 'ld-linux-x86-64.so.2\nlibc.so.6\nlibgcc_s.so.1\n' | cmp - "$name.libs"
    (
        mkdir "$name"
        cd "$name"
        mkdir left right
        for dir in left right; do
            mkdir "$dir/dir"
            touch "$dir/.dot" "$dir/A" "$dir/dir/child" "$dir/"$'line\nbreak' "$dir/"$'\xff'
            ln -s missing "$dir/link"
        done
        printf 'different content' >right/A
        cat >rows <<'ROWS'
F .dot
F A
D dir
F line\nbreak
L link
F \xff
ROWS
        { echo '[left]'; cat rows; echo '[right]'; cat rows; echo 'equal listings'; } >expected
        "$exe" left right >actual
        cmp expected actual
        cat actual

        mv right/A saved
        mkdir right/A
        { echo '[left]'; cat rows; echo '[right]'; sed 's/^F A$/D A/' rows; echo 'first difference at byte 7'; } >expected
        "$exe" left right >actual
        cmp expected actual
        tail -1 actual
        mv right tree
        mkdir right
        "$exe" left right >actual
        tail -1 actual | grep -Fx 'first difference at byte 0'

        refuse() {
            local code=0
            "$exe" "$@" >actual 2>error || code=$?
            [[ $code == 1 && ! -s actual ]]
            grep '^browse failed:' error
        }
        refuse left elsewhere
        mv right empty
        refuse left right
        ln -s tree right
        refuse left right
        mv right alias
        mkdir right
        for ((i=1; i<=257; i++)); do : >"right/$i"; done
        refuse left right
        echo "$name checks passed"
    )
done
echo 'D08 checks passed'
