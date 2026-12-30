#!/bin/bash
# SPDX-License-Identifier: MIT
# Only for a separate disposable owner, in an otherwise empty lab home.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C
umask 077
[[ $EUID != 0 && $HOME = /* && -O $HOME ]]
dir=$HOME/c04-peer
case ${1-} in
    setup)
        mkdir -m 755 -- "$dir"
        printf 'public\n' >"$dir/public.dat"
        printf 'private\n' >"$dir/private.dat"
        chmod 644 "$dir/public.dat"
        ;;
    verify) ;;
    *) exit 64 ;;
esac
[[ -d $dir && ! -L $dir && $(stat -c '%u:%a' "$dir") == "$EUID:755" ]]
cd "$dir"
for pair in public:644 private:600; do
    name=${pair%:*}
    file=$name.dat
    [[ -f $file && ! -L $file && $(stat -c '%u:%a' "$file") == "$EUID:${pair#*:}" ]]
    printf '%s\n' "$name" | cmp - "$file"
done
printf 'private.dat\0public.dat\0' | cmp - <(find . -mindepth 1 -printf '%P\0' | sort -z)
printf 'owner=%s %s modes=644,600 contents=ok\n' "$EUID" "$1"
