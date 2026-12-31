#!/bin/bash
# SPDX-License-Identifier: MIT
# Test only. The immutable lab image provides both the approved hashes and the
# signature verifier. Never install a package or use the live package database.
set -euo pipefail
[[ $UID == 1208 && $HOME == /home/a04 && $PWD == "$HOME/rebuild" ]]
grep -qw 'concordnt.d14=1' /proc/cmdline
umask 077
export LC_ALL=C SOURCE_DATE_EPOCH=0 TZ=UTC

release=/lab/InRelease
index=/lab/Packages.xz
gtk=/lab/extra/libgtk-4-1.deb
verify() {
    gpgv --keyring /usr/share/keyrings/ubuntu-archive-keyring.gpg "$1"
}
matches() {
    local actual
    actual=$(sha256sum <"$2") || return 1
    [[ $actual == "$1  -" ]]
}
# Pinned historical Ubuntu snapshot, never a freshness decision.
matches fee84c6583390df3c7501973908755a368d919b1b29c3e23e9b39a2be61f96f4 "$release"
verify "$release"
sed 's/^Suite: resolute-updates$/Suite: changed/' "$release" >changed
if verify changed >negative.log 2>&1; then exit 1; fi
grep -q 'BAD signature' negative.log
index_sha=$(awk 'length($1)==64 && $3=="main/binary-amd64/Packages.xz" {print $1}' "$release")
matches "$index_sha" "$index"
gtk_sha=$(/usr/lib/apt/apt-helper cat-file "$index" | awk '
    BEGIN {RS=""; FS="\n"}
    $1=="Package: libgtk-4-1" {
        v=a=0; h=""
        for (i=2;i<=NF;i++) {
            if ($i=="Version: 4.22.4+ds-0ubuntu0.2") v=1
            if ($i=="Architecture: amd64") a=1
            if ($i~/^SHA256: /) h=substr($i,9)
        }
        if (v && a) print h
    }')
matches "$gtk_sha" "$gtk"
echo "PASS authenticated GTK dependency $index_sha $gtk_sha and invalid signature refused"

# Local, unsigned test packages. Pin the payloads independently to the D12
# and D13 builds. No archive is accepted from a folder browsed by Explorer.
declare -A bin=(
    [12]=2210416738409877c5f39dcea8379af61707d73e998586a7ced3138a479cf84e
    [13]=55414664c035b51871f939f6f2222ee182d5e9311a0d940eb05ac03557b82108
)
desktop=org.concordnt.Explorer.desktop
entry=fe4b4432a639ae1c905e4054255017547922dc4f65f28d62ae3644bbf56e4964
declare -A archive
build() {
    local version=$1 root=$2 dir=$HOME/pkg-$1
    mkdir -m755 "$dir" "$dir/DEBIAN"
    mkdir "$HOME/build-$version"
    (cd "$HOME/build-$version" && bash "$root/build.sh")
    sha256sum "$HOME/build-$version/explorer"
    matches "${bin[$version]}" "$HOME/build-$version/explorer"
    matches "$entry" "$root/$desktop"
    install -m755 "$HOME/build-$version/explorer" "$dir/concord-explorer"
    install -m644 "$root/$desktop" "$dir/$desktop"
    printf 'Package: explorer-fixture\nVersion: %s\nArchitecture: amd64\nMaintainer: Test <test@example.invalid>\nDescription: Offline test only\n' "$version" >"$dir/DEBIAN/control"
    dpkg-deb --root-owner-group -Znone -b "$dir" "$version.deb"
    archive[$version]=$(sha256sum <"$version.deb" | cut -d' ' -f1)
    echo "Local package $version ${archive[$version]}"
}
inventory() {
    (cd "$1" && find . -printf '%P %y %m %U:%G\n' | sort && sha256sum concord-explorer "$desktop")
}
stage() {
    local version=$1 input=$2 out=$HOME/slot-$1
    matches "${archive[$version]}" "$input" || return 1
    [[ ! -e $out ]] || return 1
    dpkg-deb -x "$input" "$out" || return 1
    matches "${bin[$version]}" "$out/concord-explorer" && matches "$entry" "$out/$desktop"
}
select_slot() {
    local slot=$HOME/slot-$1
    matches "${bin[$1]}" "$slot/concord-explorer"
    matches "$entry" "$slot/$desktop"
    ln -s "$slot" "$HOME/next"
    mv -Tf "$HOME/next" "$HOME/current"
}
build 12 /lab/prior
build 13 /lab/apps/explorer
stage 12 12.deb
select_slot 12
inventory "$HOME/current" >before
cp 13.deb changed.deb
printf x >>changed.deb
if stage 13 changed.deb; then exit 1; fi
[[ ! -e $HOME/slot-13 ]]
inventory "$HOME/current" | cmp before -
stage 13 13.deb
inventory "$HOME/current" | cmp before -
select_slot 13
[[ $(readlink "$HOME/current") == "$HOME/slot-13" ]]
# Inject a failed health decision after selection. Recovery is authorized
# only to the pinned previous fixture. Exercise the restored GUI separately.
select_slot 12
inventory "$HOME/current" | cmp before -
echo 'PASS package alteration refused, staging preserved active files, rollback restored exact inventory'
mv 12.deb 13.deb changed.deb "$HOME/"
