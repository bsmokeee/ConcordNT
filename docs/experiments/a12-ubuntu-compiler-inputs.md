# Ubuntu compiler inputs for the original console fixture

[#69](https://github.com/bsmokeee/ConcordNT/issues/69) · 2026-12-30 · AI-assisted research by `a12-ubuntu-1230` under [the confirmed claim](https://github.com/bsmokeee/ConcordNT/issues/69#issuecomment-8213717989)

For [#8](https://github.com/bsmokeee/ConcordNT/issues/8) use the explicit drivers below with the [selected snapshot](../baseline-candidates.json). Using a local compiler default leaves the [fixture harness](https://github.com/bsmokeee/ConcordNT/blob/1d75725d61d92ad5290baf3e3d39644f0d0bba8d/docs/experiments/a05-fixtures/run-fixtures.py#L170-L180) ambiguous. The unsuffixed cross package depends on **both** thread variants. Selecting POSIX directly keeps one matching runtime and avoids depending on alternatives. A different driver or missing runtime stops the comparison. There is no fallback.

| Target | Exact amd64 driver under `/usr/bin` | Binary package and version | Source and version |
|---|---|---|---|
| Native Linux | `x86_64-linux-gnu-gcc-15` | `gcc-15-x86-64-linux-gnu 15.2.0-16ubuntu1` | `gcc-15 15.2.0-16ubuntu1` |
| Win64 | `x86_64-w64-mingw32-gcc-13-posix` | `gcc-mingw-w64-x86-64-posix 13.2.0-6ubuntu1+26.1` | `gcc-mingw-w64 26.1` |

Both ELF drivers contain `--enable-threads=posix` and the corresponding `--target=x86_64-linux-gnu` or `--target=x86_64-w64-mingw32` string. The cross driver requires `gcc-mingw-w64-x86-64-posix-runtime` at that exact binary version. The `all` package `mingw-w64-x86-64-dev 13.0.0-2ubuntu1` supplies startup objects and the thread DLL. These are static observations. The downstream build must still check actual linkage and runtime requirements.

## Trust and signed inputs

I checked the full Ubuntu Archive Automatic Signing Key (2018) fingerprint `F6ECB3762474EDA9D21B7022871920D1991BC93C` independently of the snapshot in the [Ubuntu security guidance](https://documentation.ubuntu.com/security/software-integrity/image-verification/) and [Ubuntu Security FAQ](https://wiki.ubuntu.com/Security/FAQ) over HTTPS. I matched just that RSA-4096 archive key in the [official keyring](https://archive.ubuntu.com/ubuntu/project/ubuntu-archive-keyring.gpg). The SHA-256 of those 3,607 bytes and of the key packet body appear in the replay below. Trust rests on these Ubuntu publications and HTTPS. The CD image key was never selected. Ubuntu Base image verification remains separate.

Following [Ubuntu archive verification](https://documentation.ubuntu.com/security/software-integrity/archive-verification/) and the [snapshot guide](https://ubuntu.com/os/docs/latest/how-to/software/updates/snapshot-service/), I rechecked the three exact #69 InRelease hashes and verified their OpenPGP cleartext signatures with the pinned archive key and Python cryptography. All three identify Ubuntu, codename `resolute`, list `amd64`, and omit `Valid-Until`. The signatures authenticate the contents. They do not independently attest the snapshot URL or guarantee freshness.

| Suite | Signed Date field (UTC) | Signature creation (UTC) | RSA/SHA-512 |
|---|---|---|---|
| resolute | 2026-04-23 17:07:15 | 2026-04-23 17:07:30 | VALID |
| resolute-updates | 2026-12-27 07:43:48 | 2026-12-27 07:44:11 | VALID |
| resolute-security | 2026-12-27 07:43:27 | 2026-12-27 07:43:46 | VALID |

All six compressed indexes matched their signed SHA256 section, including lengths.

```text
resolute          main      1480032 ed9ac41cb263efaecc5a06a0742dc56570e2fb5ff94c4f2e4b2fbdcddd73cf24
resolute          universe 15960824 1587be86d66d38542325215e0e109f75bd695c8f24d793ace2762038a6ad581e
resolute-updates  main      1088728 3fd3fda31ee8d2a07c1b2adf0fa568a10f86a6d165fd78f2836256d97dd65f33
resolute-updates  universe   816672 2de3237b88e2400d2faae0b26131bf6b218ddd191d6bd68464cf0301b84ccf8e
resolute-security main       871904 7f77d44826fba5632ccf5f085350701ed16a6cee4deb4c6bb2e6b16588da16b3
resolute-security universe   627500 0d1b8d53f62a0181ef08bde25d54c2251a253588eb336262e71b32e4506f3cd8
```

## Resolution and results

On non-elevated Windows AMD64 with Python 3.12.16 and cryptography 50.0.2, I resolved the two drivers plus `libc6-dev` in separate processes with empty output directories. This is a private metadata resolution. I started without an installed package set and followed named Depends and Pre-Depends, excluding recommendations, suggestions and implicit Essential packages. Priority is updates, then security, then base, main before universe. No phased selection or alternative expression occurred in this closure. Selected versions were at least as new as the other available versions, with identical hashes on ties. The private check evaluated [Debian versions](https://www.debian.org/doc/debian-policy/ch-controlfields.html#version) on 126 required relationships and six applicable named Breaks/Conflicts. All passed.

```text
python -B resolve.py trial1    43 packages   129009430 bytes   updates 26   base 17
python -B resolve.py trial2    43 packages   129009430 bytes   updates 26   base 17
Both plan.tsv SHA-256          6ff6c0778953a821483c7ed7e740bb145c2ad3af10777ab9722c12665bbd20d4
python -B payloads.py          VERIFIED 43 MISSING set()
python -B controls.py          REFUSED changed signed text
                               REFUSED changed index
                               REFUSED missing runtime
                               REFUSED substituted driver
```

I fetched each selected Filename from the same snapshot, checked Size and SHA256 before reading members, then inspected data.tar.zst using bsdtar 3.8.9, libzstd 1.5.7 and tarfile in memory. Controls changed one signed byte before RSA verification, flipped the first byte of the base main index, omitted the required POSIX runtime from the set and compared native driver bytes against the cross pin. The commands above name private analysis steps. The standalone replay below regenerates their complete package selection and exact digest.

<details>
<summary>Package and file SHA-256 evidence</summary>

Key archives relative to the snapshot root

```text
df0e5375c9e981b18e396c2e9ec1e359f226576a9b94a311bf07603f3ca6023a  pool/main/g/gcc-15/gcc-15-x86-64-linux-gnu_15.2.0-16ubuntu1_amd64.deb
0855fa1d4a618550faac3a3e4352aa3226833b28184ad3c3b496a68a22c4eda2  pool/universe/g/gcc-mingw-w64/gcc-mingw-w64-x86-64-posix_13.2.0-6ubuntu1+26.1_amd64.deb
aca6b438e0b55b11cedcf1170a1ee26e7979e34192e34f6e6389e560908a5bfc  pool/universe/g/gcc-mingw-w64/gcc-mingw-w64-x86-64-posix-runtime_13.2.0-6ubuntu1+26.1_amd64.deb
369a136f17d4a6962249a46f6088ef0d9efa9b7f5af495e613aa412d70378aac  pool/main/g/glibc/libc6-dev_2.43-2ubuntu2.9_amd64.deb
834fc1d3daaf53ed5dda13a9ac16695f48cc54797557dbb86db90db64e4f7c5e  pool/main/g/gcc-16/libgcc-s1_16-20260322-1ubuntu1.1_amd64.deb
da40b9e2ae89d98d44b547a9e4fd01862858edb176bade9f12ad143e7ae7efe4  pool/universe/m/mingw-w64/mingw-w64-x86-64-dev_13.0.0-2ubuntu1_all.deb
```

Selected file bytes inside authenticated archives

```text
30510b346885152c4fce41d2b501751c95d3690b1c34eaa04ebb970e70eae620  usr/libexec/gcc/x86_64-linux-gnu/15/cc1
b5f1b773a7c733738352000c92a077dc5852a1a2fc6d836b1e411be1e9ec5f88  usr/bin/x86_64-linux-gnu-gcc-15
fccf18fc711b8b20ce898d5e420a6d08c17b7ab775107fa0883160ad1cfc8b88  usr/bin/x86_64-w64-mingw32-gcc-13-posix
3c2fca75a1941be7a7cf27ea2471b8d0d5e26b06c72b601f27b5fe43753f0cc3  usr/lib/gcc/x86_64-w64-mingw32/13-posix/cc1
6dbb62ccecc0011e71cb258ed84adb7f5b6078ef4fa6b21b66fcd4375af004af  usr/lib/gcc/x86_64-w64-mingw32/13-posix/libgcc.a
306983c483d96a6d08a2df044e360f0962e21dac021baf8311d3c0cb3b2c9def  usr/lib/gcc/x86_64-w64-mingw32/13-posix/libgcc_s_seh-1.dll
74e5624e4c170ab0583b76f7dd2ccbb84a97abdfbb3aeccd8b20780d2fcbfbfa  usr/lib/x86_64-linux-gnu/libc.so.6
d9c2e7a0c0f3dbfc0ff2dec153b0d044cf49d66d64d736b5d1db8ae25ca9c75e  usr/lib/gcc/x86_64-linux-gnu/15/libgcc.a
e898b75d98406c52d1297317440c172d435f2f2d8edfe0cc067681a990923343  usr/lib/x86_64-linux-gnu/libgcc_s.so.1
bf0888ba8495a42aab6eb31058e903196c803bbb5db16e26a3a812087bf07c50  usr/x86_64-w64-mingw32/lib/crt2.o
db1a0fc43ab2f0f8d9c87712567f79601b5f868b9bed514d3335f9016de692ec  usr/x86_64-w64-mingw32/lib/libwinpthread-1.dll
```

Each package has a notice or doc link under `usr/share/doc/<package>`. The driver notices resolve to `gcc-15-base/copyright` and `gcc-mingw-w64-base/copyright`. Review [GPLv3](https://www.gnu.org/licenses/gpl-3.0.html) and the [GCC Runtime Library Exception](https://www.gnu.org/licenses/gcc-exception-3.1.html) for the files to which each applies. The cross notice refers to older GCC packaging. The MinGW development notice contains multiple terms, including ZPL-2.1 and public domain entries. These are references for review. Package metadata cannot grant redistribution approval.

</details>

<details>
<summary>Reproduce the full selection in a new directory</summary>

Use [this snapshot root](https://snapshot.ubuntu.com/ubuntu/20261228T000000Z/). Save `dists/SUITE/InRelease` as `SUITE.InRelease` and `dists/SUITE/COMPONENT/binary-amd64/Packages.xz` as `SUITE-COMPONENT.xz` in `../research/ubuntu-20261228T000000Z/`. Keep the independently checked archive keyring as `ubuntu.gpg` in each scratch directory. No key import. Run the following as `python -B replay.py` in each. It uses only the exact pinned [OpenPGP](https://www.rfc-editor.org/rfc/rfc9580.html#section-7) layout. All fixed offsets depend on the full digest checks. Do not extend this parser to new inputs. The SHA-1 operation identifies the v4 key only. For independent validation with an existing trusted Ubuntu archive keyring, also run `gpgv --status-fd 1 --keyring /usr/share/keyrings/ubuntu-archive-keyring.gpg SUITE.InRelease` on each and require exit zero and the full VALIDSIG fingerprint above. I did not run gpgv here.

The replay checks the selected manifest against the measured digest without repeating the version comparisons. Its tab-separated columns are given in `fields`. An absent Source means the binary name and version. A source name without a parenthesized version inherits the binary version.

```python
from pathlib import Path
from hashlib import sha256
from base64 import b64decode
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes
import re, lzma, hashlib

if not __debug__:
    raise RuntimeError("Assertions required")
root = Path("../research/ubuntu-20261228T000000Z")
fpr = bytes.fromhex("F6ECB3762474EDA9D21B7022871920D1991BC93C")
ring = Path("ubuntu.gpg").read_bytes()
assert sha256(ring).hexdigest() == "80a36b0a6de2f69f49d2df75ef473ccde121e9e190b9ea01d20a4f63778d5c31"
k = ring[2407:2932]
assert hashlib.sha1(b"\x99\x02\x0d"+k).digest() == fpr
assert sha256(k).hexdigest() == "80accbc93366d3021a11602151f251253bfdfd60bbd3afc0c502e0dc7e22cc05"
key = rsa.RSAPublicNumbers(65537, int.from_bytes(k[8:520], "big")).public_key()
pins = {
    "resolute": "45f95ce276cdba3e41870516a130e03c58b8b7a79e9546b0efe9e526d255740c",
    "resolute-updates": "fee84c6583390df3c7501973908755a368d919b1b29c3e23e9b39a2be61f96f4",
    "resolute-security": "7f7db9aa07fdca5666231c416db426dbd8a561f9163fac204fd20c778a08766b",
}
data = {}
for suite, expected in pins.items():
    raw = (root / (suite+".InRelease")).read_bytes()
    assert sha256(raw).hexdigest() == expected
    msg, arm = raw.split(b"\n\n", 1)[1].split(b"\n-----BEGIN PGP SIGNATURE-----\n\n")
    sig = b64decode(arm.split(b"\n=")[0].replace(b"\n",b""), validate=True)
    assert sig[:12] == bytes.fromhex("8902330401010a001d162104") and sig[12:32] == fpr
    plain = b"\r\n".join(line.rstrip(b" \t") for line in msg.split(b"\n"))
    key.verify(sig[54:], plain+sig[3:38]+bytes.fromhex("04ff00000023"), padding.PKCS1v15(), hashes.SHA512())
    print("VALID", suite, int.from_bytes(sig[34:38], "big"))
    for comp in ["main", "universe"]:
        pat = r"^ ([a-f0-9]{64}) +(\d+) +"+comp+r"/binary-amd64/Packages\.xz$"
        (digest, n), = re.findall(pat, msg.decode().split("\nSHA256:\n")[1], re.M)
        blob = (root / (suite+"-"+comp+".xz")).read_bytes()
        assert len(blob) == int(n) and sha256(blob).hexdigest() == digest
        data[suite,comp] = blob

by = {}
for suite in ("resolute-updates", "resolute-security", "resolute"):
    for comp in ("main", "universe"):
        for b in lzma.decompress(data[suite,comp]).split(b"\n\n"):
            if b.startswith(b"Package: "):
                by.setdefault(b.split(b"\n",1)[0][9:].decode(), (suite,comp,b))
todo = ["gcc-15-x86-64-linux-gnu", "libc6-dev", "gcc-mingw-w64-x86-64-posix"]
plan = {}
fields = "Package suite component Architecture Version Source Filename Size SHA256 Pre-Depends Depends".split()
while todo:
    name = todo.pop()
    if name in plan:
        continue
    s,c,b = by[name]
    d = dict(re.findall(r"^([^ :\n]+): (.+)$", b.decode(), re.M), suite=s, component=c)
    assert d["Architecture"] in ("amd64","all") and "Phased-Update-Percentage" not in d
    plan[name] = "\t".join(d.get(k,"") for k in fields) + "\n"
    for field in ("Pre-Depends","Depends"):
        if field in d:
            for edge in d[field].split(", "):
                assert re.fullmatch(r"[a-z0-9+.-]+(?: \((?:<<|<=|=|>=|>>) [^ )]+\))?", edge)
                todo.append(edge.split()[0])
out = "".join(plan[n] for n in sorted(plan)).encode()
assert sha256(out).hexdigest() == "6ff6c0778953a821483c7ed7e740bb145c2ad3af10777ab9722c12665bbd20d4"
with Path("plan.tsv").open("xb") as f:
    f.write(out)
print(len(plan), sha256(out).hexdigest())
```

Observed replay output

```text
VALID resolute 1776964050
VALID resolute-updates 1798357451
VALID resolute-security 1798357426
43 6ff6c0778953a821483c7ed7e740bb145c2ad3af10777ab9722c12665bbd20d4
```

For each TSV row, fetch the snapshot Filename, require both recorded Size and SHA256, and stop on missing or changed bytes. On a host with dpkg-deb, a separate read-only check for regular members is `dpkg-deb --fsys-tarfile PACKAGE.deb | tar -xOf - ./usr/bin/x86_64-w64-mingw32-gcc-13-posix | sha256sum` with pipeline failures enabled. Compare with the member pins above. No package scripts are needed.

</details>

The research leaves a clean Ubuntu Base package-manager transaction, source and notice clearance, independent review, driver execution and the actual fixture build open. It changes no #39 or #40 evidence and grants no installation or release approval.
