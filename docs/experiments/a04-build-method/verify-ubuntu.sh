#!/bin/bash
# SPDX-License-Identifier: MIT
# ConcordNT #8 Ubuntu research recipe. Run only in a separately verified,
# offline, already provisioned Ubuntu root; never against a host sysroot.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C TZ=UTC
umask 077
die() { printf 'REFUSED: %s\n' "$*" >&2; exit 1; }
[[ $# == 3 ]] || die 'usage: verify-ubuntu.sh ACTIONS.tsv VERIFIED-FILES.sha256 NEW-OUTPUT-DIR'
[[ $EUID != 0 && $(uname -sm) == 'Linux x86_64' ]] || die 'non-root x86-64 Linux required'
[[ $(dpkg --print-architecture) == amd64 ]] || die 'amd64 dpkg required'
grep -Eq '^ID="?ubuntu"?$' /etc/os-release && grep -Eq '^VERSION_ID="?26\.04"?$' /etc/os-release &&
    grep -Eq '^VERSION_CODENAME="?resolute"?$' /etc/os-release || die 'Ubuntu resolute root required'
# Conservative mount check, not an attestation of the root or namespace.
awk '$5 != "/" && $5 !~ /^\/(proc|sys|dev)(\/|$)/ {print; bad=1} END {exit bad}' /proc/self/mountinfo ||
    die 'unexpected submount: use independently isolated root, not host bind mounts'
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
actions=$(realpath -e -- "$1")
manifest=$(realpath -e -- "$2")
[[ -f $actions && -f $manifest ]] || die 'missing input data'
mkdir -- "$3" || die 'output must be a new directory'
out=$(realpath -e -- "$3")
[[ $out =~ ^/[A-Za-z0-9_./-]+$ ]] || die 'output path must be simple'
# Keep original streams open until the producer has finished. A logger failure
# is part of the transaction's result, including on producer error paths.
finish_logs() {
    local producer=$1 sink=0
    trap - EXIT
    exec 1>&3 2>&4 3>&- 4>&-
    wait "$log_pid" || sink=$?
    if (( producer != 0 || sink != 0 || build_complete != 1 )); then
        printf 'REFUSED: producer=%d log_sink=%d build_complete=%d\n' "$producer" "$sink" "$build_complete" >&2 || :
        if (( producer != 0 )); then exit "$producer"; fi
        if (( sink != 0 )); then exit "$sink"; fi
        exit 1
    fi
    # Verdict goes to the original stdout only, after the sink has closed.
    printf 'result=PASS (two builds, one provisioned Ubuntu root; research only)\n'
}
build_complete=0
exec 3>&1 4>&2
exec > >(tee --output-error=warn "$out/run.log") 2>&1
log_pid=$!
trap 'finish_logs "$?"' EXIT
hash() { sha256sum -- "$1" | cut -d ' ' -f1; }
printf 'uid=%s kernel=%s\n' "$EUID" "$(uname -sr)"
[[ $(hash "$actions") == c9e7b79e178e7dd5669c07fb3728786da289115bb920db56c0ec828a1f595e7b ]] ||
    die 'action projection mismatch'
cp -- "$actions" "$out/actions.tsv"
cp -- "$manifest" "$out/verified-files.sha256"
[[ $(hash "$here/probe.c") == 1d3701ecd0a3c9659828943eaaece1ebff227f59511329956b403e95ca20cb21 ]] ||
    die 'original source mismatch'
# Canonical projection: installed-only Package, Version, Architecture; no header.
dpkg-query --admindir=/var/lib/dpkg -W -f='${db:Status-Status}\t${Package}\t${Version}\t${Architecture}\n' |
    awk -F '\t' 'BEGIN {OFS="\t"} $1=="installed" {print $2,$3,$4}' |
    sort -t $'\t' -k1,1 > "$out/installed.tsv"
[[ $(wc -l < "$out/installed.tsv") == 122 &&
    $(hash "$out/installed.tsv") == a885aa2e067dbe11e3d68268dc5bb520537cc1b4eeb33cd3f0ff21549a9d0d93 ]] ||
    die 'installed package projection mismatch (do not install or relax the pin)'
sha256sum "$here/probe.c" "$out/"{actions.tsv,installed.tsv,verified-files.sha256}
printf 'package_projection=PASS\n'

# Independently prepared canonical-file hashes, NOT hashes learned from this root.
last_byte=$(tail -c 1 -- "$out/verified-files.sha256" | od -An -tu1 | tr -d '[:space:]') ||
    die 'cannot read verified-files manifest terminator'
[[ $last_byte == 10 ]] || die 'verified-files manifest must end in LF'
declare -A expected
while IFS= read -r line; do
    [[ $line =~ ^([a-f0-9]{64})\ \ (/usr/(bin|lib|libexec|include)/[A-Za-z0-9_./+-]+)$ ]] ||
        die 'invalid verified-files manifest record'
    digest=${BASH_REMATCH[1]}; path=${BASH_REMATCH[2]}
    [[ $(realpath -e -- "$path") == "$path" && -f $path && ! ${expected[$path]+present} ]] ||
        die "noncanonical, missing or duplicate manifest path: $path"
    [[ $(hash "$path") == "$digest" ]] || die "verified-file mismatch: $path"
    expected[$path]=$digest
done < "$out/verified-files.sha256"
[[ ${#expected[@]} -gt 0 ]] || die 'empty verified-files manifest'
check_file() {
    local p
    p=$(realpath -e -- "$1") || die "missing input: $1"
    [[ ${expected[$p]+present} ]] || die "unverified tool/header/library: $p"
    [[ $(hash "$p") == "${expected[$p]}" ]] || die "changed input: $p"
    printf '%s  %s\n' "${expected[$p]}" "$p" >> "$out/observed-files.sha256"
}
require_pin() {
    local p
    check_file "$1"
    p=$(realpath -e -- "$1")
    [[ ${expected[$p]} == "$2" ]] || die "published archive member pin mismatch: $1"
}
gcc=/usr/bin/x86_64-linux-gnu-gcc-15
as=/usr/bin/x86_64-linux-gnu-as
ld=/usr/bin/x86_64-linux-gnu-ld
readelf=/usr/bin/x86_64-linux-gnu-readelf
cc1=/usr/libexec/gcc/x86_64-linux-gnu/15/cc1
collect2=/usr/libexec/gcc/x86_64-linux-gnu/15/collect2
loader=/lib64/ld-linux-x86-64.so.2
for f in "$gcc" "$as" "$ld" "$readelf" "$cc1" "$collect2" "$loader"; do check_file "$f"; done
require_pin "$gcc" b5f1b773a7c733738352000c92a077dc5852a1a2fc6d836b1e411be1e9ec5f88
require_pin "$cc1" 30510b346885152c4fce41d2b501751c95d3690b1c34eaa04ebb970e70eae620
require_pin /usr/lib/x86_64-linux-gnu/libc.so.6 74e5624e4c170ab0583b76f7dd2ccbb84a97abdfbb3aeccd8b20780d2fcbfbfa
require_pin /usr/lib/gcc/x86_64-linux-gnu/15/libgcc.a d9c2e7a0c0f3dbfc0ff2dec153b0d044cf49d66d64d736b5d1db8ae25ca9c75e
require_pin /usr/lib/x86_64-linux-gnu/libgcc_s.so.1 e898b75d98406c52d1297317440c172d435f2f2d8edfe0cc067681a990923343
[[ ! -s /etc/ld.so.preload ]] || die 'unexpected global loader preload'
clean() { env -i PATH=/usr/bin:/bin LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=0 "$@"; }
# Use the pinned loader's listing mode, not ldd or an arbitrary executable.
check_dynamic() {
    local file=$1 log=$2 p
    clean "$loader" --list "$file" > "$log" || die "loader list failed: $file"
    awk '
        $1 ~ /^linux-vdso\.so/ && NF==2 {next}
        $2=="=>" && $3 ~ /^\// && NF==4 {print $3; next}
        $1 ~ /^\// && NF==2 {print $1; next}
        {bad=1}
        END {exit bad}
    ' "$log" > "$log.paths" || die "unexpected loader mapping: $file"
    [[ -s $log.paths ]] || die "no dynamic paths: $file"
    while IFS= read -r p; do check_file "$p"; done < "$log.paths"
}
for f in "$gcc" "$as" "$ld" "$readelf" "$cc1" "$collect2"; do
    check_dynamic "$f" "$out/$(basename "$f").loader"
done
[[ $(clean "$gcc" -dumpmachine) == x86_64-linux-gnu &&
    $(clean "$gcc" -dumpfullversion) == 15.2.0 ]] || die 'unexpected GCC target/version'
for f in "$gcc" "$as" "$ld" "$readelf"; do
    clean "$f" --version > "$out/$(basename "$f").version"
done
printf 'ConcordNT A04 build probe: OK\n' > "$out/expected.stdout"
for name in build-a build-b; do
    d="$out/$name"
    mkdir "$d" "$d/home" "$d/tmp" "$d/dispatch"
    cp "$here/probe.c" "$d/probe.c"
    [[ $(hash "$d/probe.c") == 1d3701ecd0a3c9659828943eaaece1ebff227f59511329956b403e95ca20cb21 ]] ||
        die 'copied source mismatch'
    # -B selects these original dispatchers. Their log proves actual invocations;
    # they exclusively exec the checked absolute paths, never a PATH lookup.
    for kind in as ld; do
        real=/usr/bin/x86_64-linux-gnu-$kind
        printf '#!/bin/bash\nset -eu\nprintf "%%s\\n" %s >> "$A04_TOOL_LOG"\nexec %s "$@"\n' \
            "$real" "$real" > "$d/dispatch/$kind"
        chmod 700 "$d/dispatch/$kind"
    done
    buildenv=(env -i PATH=/usr/bin:/bin LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=0
        HOME="$d/home" TMPDIR="$d/tmp" A04_TOOL_LOG="$d/actual-tools.log")
    driver=("$gcc" "-B$d/dispatch/" -fno-use-linker-plugin)
    for kind in as ld cc1 collect2; do
        case $kind in as|ld) want="$d/dispatch/$kind";; cc1) want=$cc1;; collect2) want=$collect2;; esac
        got=$("${buildenv[@]}" "${driver[@]}" "-print-prog-name=$kind")
        [[ $got == /* && $(realpath -e -- "$got") == "$(realpath -e -- "$want")" ]] ||
            die "GCC $kind resolution mismatch: $got"
        printf '%s\t%s\n' "$kind" "$got" >> "$d/driver-paths.tsv"
    done
    (
        cd "$d"
        compile=("${buildenv[@]}" "${driver[@]}" -v -std=c17 -O2 -g -Wall -Wextra -Werror
            -fPIE "-ffile-prefix-map=$d=." -MD -MF deps.d -c probe.c -o probe.o)
        link=("${buildenv[@]}" "${driver[@]}" -v -fPIE -pie -Wl,-z,relro,-z,now,--build-id=sha1,-t
            probe.o -o probe)
        printf '%q ' "${compile[@]}" > compile.command; printf '\n' >> compile.command
        printf '%q ' "${link[@]}" > link.command; printf '\n' >> link.command
        "${compile[@]}" > compile.stdout 2> compile.stderr
        # GCC emits whitespace-free dependency paths in this controlled tree.
        awk '{for(i=1;i<=NF;i++) if($i!="\\" && $i!="probe.o:") print $i}' deps.d > headers.paths
        [[ -s headers.paths ]] || die 'missing compiler dependency list'
        while IFS= read -r p; do
            [[ $p == probe.c ]] && continue
            [[ $p == /* ]] || die "unexpected header path: $p"
            check_file "$p"
        done < headers.paths
        [[ $(cat actual-tools.log) == "$as" ]] || die 'assembler dispatcher not invoked exactly once'
        "${link[@]}" > link.trace 2> link.stderr
        printf '%s\n%s\n' "$as" "$ld" > expected-tools.log
        cmp expected-tools.log actual-tools.log || die 'actual assembler/linker dispatch mismatch'
        # GNU ld -t emits one input filename per line (including linker-script inputs).
        [[ -s link.trace ]] || die 'empty linker trace'
        while IFS= read -r p; do
            [[ $p == probe.o || $p == "$d/probe.o" ]] && continue
            [[ $p == /* ]] || die "unexpected linker input: $p"
            check_file "$p"
        done < link.trace
        clean "$readelf" -h -l -d probe > elf.txt
        grep -Eq 'Class:[[:space:]]+ELF64' elf.txt &&
            grep -Eq 'Type:[[:space:]]+DYN' elf.txt &&
            grep -Eq 'Machine:[[:space:]]+Advanced Micro Devices X86-64' elf.txt &&
            grep -Fq '[Requesting program interpreter: /lib64/ld-linux-x86-64.so.2]' elf.txt ||
            die 'ELF/PIE/interpreter mismatch'
        check_dynamic "$d/probe" "$d/probe.loader"
        "${buildenv[@]}" ./probe > probe.stdout
        cmp "$out/expected.stdout" probe.stdout || die 'unexpected native probe output'
        sha256sum probe > probe.sha256
        printf '%s: ' "$name"; cat probe.sha256
    )
done
cmp "$out/build-a/probe" "$out/build-b/probe" || die 'build bytes differ'
cmp "$out/build-a/probe.stdout" "$out/build-b/probe.stdout" || die 'output differs'
sort -u "$out/observed-files.sha256" -o "$out/observed-files.sha256"
build_complete=1
