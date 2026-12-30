# Ubuntu Base 26.04.1 amd64 comparison tables

These are projections for the [Ubuntu build recipe](https://github.com/bsmokeee/ConcordNT/blob/1fe43500f23cc90ccb8fd701278a73f734a36372/docs/experiments/a04-build-method/UBUNTU.md).
The [APT 3.0.3 simulation](https://github.com/bsmokeee/ConcordNT/issues/8#issuecomment-8214977123) found 35 additions, eight upgrades and no removals. The image contains APT 3.2.0. Compare the actual transaction and installed inventory separately.

| File | Rows | Fields in order |
|---|---:|---|
| `actions.tsv` | 43 | Package, Version, Architecture, Size (compressed bytes), SHA256 |
| `expected-installed.tsv` | 122 | Package, Version, Architecture |

## Reconstruct offline

Independently verify the [Ubuntu Base archive](https://github.com/bsmokeee/ConcordNT/issues/8#issuecomment-8214056501) and the [signed compiler snapshot](../a12-ubuntu-compiler-inputs.md) before using their metadata. Work in a separate directory.

1. Read the archive's unique regular `var/lib/dpkg/status` member as data. Its SHA-256 is `58dc03e6309fc844d138ed6546363100a7a6a4ca9dd7b3bb3cabc17d9e1795aa`. Index the 87 installed records by Package, keeping Version and Architecture.
2. From the snapshot replay's 43-row `plan.tsv`, take columns **1, 5, 4, 8, 9** in that order. Match against the base by name, version and architecture. Omit the sole exact match, `libgmp10 2:6.3.0+dfsg-5ubuntu2 amd64`. Keep the seven changed and 35 absent packages.
3. Add the extra upgrade selected by APT outside the plan. From `dists/resolute-updates/main/binary-amd64/Packages.xz` take `libc-bin` for amd64, upgrading `2.43-2ubuntu2.3` to `2.43-2ubuntu2.9` (701,210 bytes). The 43 actions total 129,453,954 compressed bytes.
4. Overlay the first three fields of each action on the base by package name. Eight versions change and 35 names are new, giving 122 names. Write both tables sorted by package name in byte order, UTF-8, no header, one tab between fields and one LF after every row.

Check both the reconstruction and the checked-in copies against [the independent projection](https://github.com/bsmokeee/ConcordNT/issues/8#issuecomment-8214982492). Run in each directory.

```sh
sha256sum -c <<'EOF'
c9e7b79e178e7dd5669c07fb3728786da289115bb920db56c0ec828a1f595e7b  actions.tsv
a885aa2e067dbe11e3d68268dc5bb520537cc1b4eeb33cd3f0ff21549a9d0d93  expected-installed.tsv
EOF
```

Stop on any difference. Use `diff -u expected-installed.tsv observed.tsv` on an independently collected inventory in the same format. The build still needs a trusted root, an independently sourced file manifest, package verification, and actual build logs and output hashes.
