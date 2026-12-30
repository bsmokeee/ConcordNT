#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Independent research probe only. Does not install, fetch or modify system files.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C TZ=UTC
umask 077

if [[ $(id -u) -eq 0 ]]; then
    printf '%s\n' 'Refusing to run as root.' >&2
    exit 1
fi
if [[ $(uname -m) != x86_64 || $(uname -s) != Linux ]]; then
    printf '%s\n' 'This observed toolchain lock is for x86-64 Linux only.' >&2
    exit 1
fi
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
cd -- "$here"
printf 'effective_uid=%s\narchitecture=%s\nhost_kernel=%s\n' "$(id -u)" "$(uname -m)" "$(uname -r)"
printf 'compiler=%s\nlinker=%s\nlibc=%s\n' \
    "$(gcc -dumpfullversion) ($(gcc -dumpmachine))" \
    "$(ld --version | sed -n '1p')" "$(getconf GNU_LIBC_VERSION)"
printf 'source_sha256='
sha256sum probe.c
printf '%s\n' 'Checking observed toolchain file hashes (not a complete package lock)...'
sha256sum --strict --quiet -c toolchain.sha256
printf '%s\n' 'toolchain_hash_check=PASS'

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
for run in build-a build-b; do
    dir="$work/$run"
    mkdir -p -- "$dir"/{home,tmp}
    cp -- probe.c "$dir/probe.c"
    (
        cd -- "$dir"
        # Fresh environment and independent build tree for each invocation.
        printf '%s\n' "compile_$run=gcc -std=c17 -O2 -g -Wall -Wextra -Werror -fPIE -pie -ffile-prefix-map=BUILD_DIR=. -Wl,-z,relro,-z,now -Wl,--build-id=sha1 probe.c -o probe"
        env -i PATH=/usr/bin:/bin LC_ALL=C TZ=UTC HOME="$dir/home" TMPDIR="$dir/tmp" SOURCE_DATE_EPOCH=0 \
            /usr/bin/gcc -std=c17 -O2 -g -Wall -Wextra -Werror -fPIE -pie \
            "-ffile-prefix-map=$dir=." -Wl,-z,relro,-z,now -Wl,--build-id=sha1 \
            probe.c -o probe
        readelf -h probe | grep -E 'Class:|Type:|Machine:'
        readelf -h probe | grep -Eq 'Class:[[:space:]]+ELF64'
        readelf -h probe | grep -Eq 'Machine:[[:space:]]+Advanced Micro Devices X86-64'
        # Test only the original, locally built benign probe: no foreign binaries.
        actual=$(env -i PATH=/usr/bin:/bin LC_ALL=C TZ=UTC HOME="$dir/home" ./probe)
        [[ "$actual" == 'ConcordNT A04 build probe: OK' ]]
        printf 'run_%s=%s\n' "$run" "$actual"
        printf 'sha256_%s=' "$run"
        sha256sum probe
    )
done
cmp -- "$work/build-a/probe" "$work/build-b/probe"
printf '%s\n' 'bit_for_bit_comparison=PASS' 'result=PASS (same observed environment; research probe only)'
