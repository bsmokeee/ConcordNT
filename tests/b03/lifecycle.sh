#!/bin/bash
# SPDX-License-Identifier: MIT
# Run separately in two new disposable standard accounts. Keep all fixtures local.
set -euo pipefail
umask 077

tool=$1
[[ $tool == /* && -x $tool && $EUID != 0 ]]
root=$HOME/.concordnt-apps
export WINEPREFIX=$HOME/unmanaged XDG_CONFIG_HOME=$HOME/unmanaged
export XDG_DATA_HOME=$HOME/unmanaged XDG_CACHE_HOME=$HOME/unmanaged XDG_STATE_HOME=$HOME/unmanaged

deny() {
    local rc=0
    "$@" >/dev/null 2>&1 || rc=$?
    [[ $rc == 1 ]] || { echo "Expected refusal, got $rc" >&2; exit 1; }
}

state() {
    "$tool" with "$1" /bin/bash -eu -c '
        expected=$HOME/.concordnt-apps/$1/active
        paths=("$WINEPREFIX" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME" "$XDG_CACHE_HOME" "$XDG_STATE_HOME")
        names=(prefix config data cache state)
        for i in 0 1 2 3 4; do
            d=${paths[i]}
            [[ $d == "$expected/${names[i]}" && ! -L $d ]]
            [[ $(stat -c "%u:%a" "$d") == "$EUID:700" ]]
            if [[ $2 == write ]]; then printf "%s\n" "$EUID-$1-$i" > "$d/same.txt"; fi
            [[ $(<"$d/same.txt") == "$EUID-$1-$i" ]]
        done
    ' _ "$1" "$2"
}

case $2 in
    setup)
        [[ ! -e $root && ! -L $root ]]
        deny "$tool" create ../outside
        deny "$tool" with missing /bin/true
        [[ ! -e $root ]]
        for id in writer paint; do
            "$tool" create "$id"
            deny "$tool" create "$id"
            state "$id" write
        done
        rc=0
        "$tool" with writer /bin/bash -c '
            [[ $# == 4 && $1 == "a b" && -z $2 && $3 == "\$x" && $4 == "*" ]] && exit 42
        ' _ 'a b' '' '$x' '*' || rc=$?
        [[ $rc == 42 ]]
        "$tool" with writer /bin/bash -eu -c '
            "$1" with paint /bin/true
            rc=0
            "$1" uninstall writer 2>/dev/null || rc=$?
            [[ $rc == 1 ]]
        ' _ "$tool"
        state writer read
        state paint read
        [[ ! -e $HOME/unmanaged ]]
        ln -s writer "$root/alias"
        deny "$tool" with alias /bin/true
        "$tool" create partial
        chmod 755 "$root/partial/active/config"
        deny "$tool" uninstall partial
        chmod 700 "$root/partial/active/config"
        mv "$root/partial/active/data" "$root/partial/active/kept"
        deny "$tool" with partial /bin/true
        ln -s kept "$root/partial/active/data"
        deny "$tool" with partial /bin/true
        [[ -d $root/partial/active/kept && ! -e $root/partial/removed ]]
        printf 'uid=%s private-paths=10 nested=ok busy=refused argv-exit=42\n' "$EUID"
        ;;
    peer)
        peer=$3
        [[ $peer == /* && $peer != "$HOME" && -d $peer && -x $peer && ! -O $peer ]]
        file=$peer/.concordnt-apps/writer/active/config/same.txt
        if cat "$file" >/dev/null 2>&1; then exit 1; fi
        if (printf 'unexpected\n' >> "$file") 2>/dev/null; then exit 1; fi
        deny env HOME="$peer" "$tool" uninstall writer
        printf 'uid=%s peer-read=denied peer-write=denied foreign-home=refused\n' "$EUID"
        ;;
    restore)
        state writer read
        state paint read
        "$tool" uninstall writer
        deny "$tool" with writer /bin/true
        deny "$tool" create writer
        deny "$tool" uninstall writer
        [[ ! -e $root/writer/active && -f $root/writer/removed/config/same.txt ]]
        state paint read
        "$tool" restore writer
        deny "$tool" restore writer
        state writer read
        state paint read
        printf 'uid=%s writer=removed+restored paint=unchanged\n' "$EUID"
        ;;
    *) exit 2 ;;
esac
