#!/bin/bash
# SPDX-License-Identifier: MIT
# Recheck the observed A05 bytes on a private, already provisioned B01 lab.
set -euo pipefail
umask 077

if [[ $# != 3 || $1 != /* || $2 != /* || $3 != /* ]]; then
    echo "usage: $0 /absolute/console /absolute/console.exe /new/results" >&2
    exit 2
fi
elf=$1 pe=$2 results=$3
repo=$(cd "$(dirname "$0")/.." && pwd)
adapter="$repo/tools/launch-a05"
: "${CONCORDNT_WINE_BIN:?Set the private Wine bin directory}"
: "${WINEPREFIX:?Set the initialized private Wine prefix}"
[[ $EUID != 0 && $CONCORDNT_WINE_BIN = /* && $WINEPREFIX = /* ]]
export WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml='
mkdir "$results"
cd "$results"

verify_inputs() {
    [[ $(sha256sum <"$elf" | cut -d' ' -f1) == 68e1448542dfe1898fe7d373e59bf5b5746d13f8ecccc4202f02a8c4267bf6c6 ]]
    [[ $(sha256sum <"$pe" | cut -d' ' -f1) == e55fe4c14f82ea5a87a05982b6e1dcea47668635fb3f24850e8a286f88e3d2be ]]
}
verify_inputs
[[ $(sha256sum <"$CONCORDNT_WINE_BIN/wine" | cut -d' ' -f1) == 0f3a7085de3c80201caa35015d70304f88872727e709002b2f73b5537b796c7b ]]
[[ $(sha256sum <"$CONCORDNT_WINE_BIN/wineserver" | cut -d' ' -f1) == 5cd165352a18c7992b10bcf66aa5a0df8d6f00dbe03271f03d4f56dbd84d5673 ]]

# Each record is self-contained. Keep binary stdout and stderr separate.
check() {
    local id=$1 status=$2 input=$3 out=$4 err=$5 rc=0
    shift 5
    local d="$results/$group/$id"
    mkdir -p "$d/work"
    printf '%s' "$input" >"$d/in"
    printf '%s' "$out" >"$d/want-out"
    printf '%s' "$err" >"$d/want-err"
    printf '%s\0' "${cmd[@]}" "$@" >"$d/argv"
    (cd "$d/work" && exec timeout -k 5 45 "${cmd[@]}" "$@") \
        <"$d/in" >"$d/out" 2>"$d/err" || rc=$?
    echo "$rc" >"$d/exit"
    find "$d/work" -mindepth 1 -printf '%P\0' >"$d/files"
    [[ $rc == "$status" && ! -s $d/files ]]
    cmp "$d/want-out" "$d/out"
    cmp "$d/want-err" "$d/err"
}

# Measured references from issue 10. The PE emits CRLF, the ELF emits LF.
for group in before wine adapter after; do
    eol=$'\r\n'
    case $group in
        before|after) cmd=("$elf"); eol=$'\n' ;;
        wine) cmd=("$CONCORDNT_WINE_BIN/wine" "$pe") ;;
        adapter)
            # Let the direct run's server exit so the launcher must start its own.
            timeout -k 5 45 "$CONCORDNT_WINE_BIN/wineserver" -w
            echo "Direct Wine server exited before adapter C01"
            cp "$pe" "$results/console with spaces.exe"
            cmd=("$adapter" "$results/console with spaces.exe") ;;
    esac
    check C01-hello 0 '' "ConcordNT A05 console$eol" ''
    check C02-arguments 0 '' "arg1=[alpha beta]${eol}arg2=[]$eol" '' args 'alpha beta' ''
    check C03-stdin-eof 0 $'alpha beta\n' "stdin: alpha beta$eol" '' stdin
    check C04-file-roundtrip 0 '' "file: round trip and cleanup OK$eol" '' file
    check C05-intentional-error 37 '' '' "fixture: intentional failure$eol" error
    check C06-invalid-mode 64 '' '' "fixture: unsupported arguments$eol" unknown
    check C07-incomplete-args 64 '' '' "fixture: unsupported arguments$eol" args 'alpha beta'
    verify_inputs
    echo "$group C01-C07 passed"
done

refused() {
    local code=0
    "$adapter" "$1" >"$results/$2.out" 2>"$results/$2.err" || code=$?
    [[ $code == 126 && ! -s $results/$2.out ]]
    grep -Fx "launch-a05: $3" "$results/$2.err"
}

refused "$elf" elf 'unexpected A05 console'
refused console.exe relative 'expected an absolute path to console.exe'
WINEPREFIX="$results/absent" refused "$pe" prefix 'initialize the test prefix first'
mkdir fake
cp "$elf" fake/wine
CONCORDNT_WINE_BIN="$results/fake" refused "$pe" loader 'unexpected loader'
cp "$CONCORDNT_WINE_BIN/wine" fake/wine
cp "$elf" fake/wineserver
CONCORDNT_WINE_BIN="$results/fake" refused "$pe" server 'unexpected server'
