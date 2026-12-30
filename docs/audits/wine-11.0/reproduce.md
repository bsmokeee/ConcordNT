# Reproducing the Wine 11.0 evidence

[Audit and limitations](README.md) · [Issue #70](https://github.com/bsmokeee/ConcordNT/issues/70)

## Scope and environment

I ran this check in a private working directory on Windows with CPython 3.12.16, cryptography 50.0.2 and curl.exe 8.13.0 using Schannel. No Wine files were extracted to disk, imported or executed. The check reads public HTTPS inputs into memory and compares four metadata files. Preserve the TSV files as raw UTF-8 with LF endings. A checkout that converts line endings will fail the final byte comparison.

Read the [key provenance](README.md#release-and-trust-decision) first. Independently decide whether the two distribution pins are acceptable for research and check for subsequent key changes or revocation before relying on the result. Stop on a transport, trust, tool or assertion failure. Do not disable assertions, suppress TLS checks or update expected values to make a mismatch pass.

Copy the Python block below to `reproduce.py` beside the four raw TSV files in an isolated scratch directory. Run the following using a trusted interpreter with the library already available.

```text
python -I -B reproduce.py
```

## Observed output

```text
signature OK, truncation rejected
tests 1519 5d0a6ae9340c4c20754d9a44285fa09305c6d452e990b2c5ee2cfa2dad32015e
dlls 6085 c7c29c38eef2b16df8f821f1ea3f3a4518d620459892ca63217b3adc84dd1576
libraries-fonts 1401 295079b9786414c3c1439fc59c26977148a583ed14416b306bd7c0ed174b4d65
other 2064 019ac98975d06b1b24918430456a272af3c00a8eec0624e13af88dbdcd2aceef
```

Exit code 0. Each output row gives the file stem, data row count and SHA-256 over header and rows. No build or runtime measurement occurred.

## Exact-input verification and inventory check

The offsets below apply only to the pinned key and signature bytes. The first key packet provides the pinned RSA public numbers. The detached signature uses a version 4 binary-document signature, 35 signed header bytes followed by the version 4 trailer, RSA-4096 and SHA-512. The library verifies the signature on the compressed archive. SHA-1 here identifies the version 4 key fingerprint and Git object IDs. The trust decision uses the full key bytes from the two named maintainers' repositories. No identity is inferred from the user ID, issuer fields or old certificate self-signature. See [RFC 9580 §5.2.4](https://www.rfc-editor.org/rfc/rfc9580.html#section-5.2.4) and [§5.5.4](https://www.rfc-editor.org/rfc/rfc9580.html#section-5.5.4). This exact-input check provides no general OpenPGP certificate validation or revocation service.

```python
import base64, hashlib, subprocess, tarfile, io, json, re
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes
from cryptography.exceptions import InvalidSignature

def read(url):
    return subprocess.check_output(['curl.exe', '-q', '--proto', '=https',
                                    '--max-time', '80', '-fsSL', url])

def sha(b):
    return hashlib.sha256(b).hexdigest()

def armor(data):
    return base64.b64decode(b''.join(line for line in data.splitlines()
        if line and line[0] not in b'-=' and b':' not in line), validate=True)

fp = 'DA23579A74D4AD9AF9D3F945CEFAC8EAAF17519D'
deb = 'https://salsa.debian.org/wine-team/wine/-/raw/4bd10ae61f3c939942b94e70231b0576c4a0286c/debian/'
arch = 'https://gitlab.archlinux.org/archlinux/packaging/packages/wine/-/raw/f5508966ed61e8fe655a0ac2fc87559f565766b5/'
source = 'https://dl.winehq.org/wine/source/11.0/wine-11.0.tar.xz'
assert sha(read(deb + 'watch')) == '14f31f1c3edf63780f3ab7e7a7c6d04d3f15542f2a6b4b0a6dd5630dbcc5c02a'
assert sha(read(arch + 'PKGBUILD')) == 'f690e123ce8975d04d72d215555d6e5771dc72e3d0f7064a6c4eb7c624b1b8bb'
key = read(deb + 'upstream/signing-key.asc')
assert key == read(arch + 'keys/pgp/' + fp + '.asc')
assert sha(key) == '5a089944d06785a4d6a97a61d2fb6b7ec94bf55daaecbeec05c364b4639f646e'
packet = armor(key)[:528]
assert packet[:4].hex() == '99020d04' and hashlib.sha1(packet).hexdigest().upper() == fp
assert packet[8:11].hex() == '011000' and packet[523:].hex() == '0011010001'
public = rsa.RSAPublicNumbers(65537, int.from_bytes(packet[11:523], 'big')).public_key()

sig, archive = read(source + '.sign'), read(source)
assert len(sig) == 833 and sha(sig) == '854cf21b1fdb3f01f581413e5c9a50b3150d692895b15f5c58c190aff1adacfa'
assert len(archive) == 33172240 and sha(archive) == 'c07a6857933c1fc60dff5448d79f39c92481c1e9db5aa628db9d0358446e0701'
data = armor(sig)
assert len(data) == 566 and data[:12].hex() == '8902330400010a001d162104'
s = data[3:]
assert s[9:29] == bytes.fromhex(fp) and s[29:35].hex() == '050269666b4e'
assert s[35:51].hex() == '000a0910cefac8eaaf17519d861e0fff'
trailer = s[:35] + bytes.fromhex('04ff00000023')
assert hashlib.sha512(archive + trailer).digest()[:2] == s[47:49]
def verify(payload):
    public.verify(s[51:], payload + trailer, padding.PKCS1v15(), hashes.SHA512())

verify(archive)
try:
    verify(archive[:-1])
except InvalidSignature:
    print('signature OK, truncation rejected')
else:
    raise AssertionError('negative control accepted')

mirror = 'db11d0fe6a169c457e23d007e20404643d067aa8'
api = 'https://api.github.com/repos/wine-mirror/wine/git/'
root = json.loads(read(api + 'commits/' + mirror))['tree']['sha']
assert root == 'c143c87e72ecf5e6795b7bd802983bec54c345f4'
tree = json.loads(read(api + 'trees/' + mirror + '?recursive=1'))
assert tree['truncated'] is False and len(tree['tree']) == 12422
children, files = {}, {}
for entry in tree['tree']:
    parent, _, name = entry['path'].rpartition('/')
    children.setdefault(parent, []).append(entry)
    if entry['type'] != 'tree':
        assert entry['type'] == 'blob'
        files[entry['path']] = entry

def oid(kind, data):
    return hashlib.sha1(kind + b' %d\0' % len(data) + data).hexdigest()

def tree_id(parent):
    records = []
    order = lambda x: (x['path'] + ('/' if x['type'] == 'tree' else '')).encode()
    for x in sorted(children[parent], key=order):
        if x['type'] == 'tree':
            assert tree_id(x['path']) == x['sha']
        basename = x['path'].rsplit('/', 1)[-1]
        records.append((x['mode'].lstrip('0') + ' ' + basename).encode()
                       + b'\0' + bytes.fromhex(x['sha']))
    return oid(b'tree', b''.join(records))

assert tree_id('') == root

def names(raw):
 import struct
 n=int.from_bytes(raw[4:6],'big')
 for i in range(n):
  tag,_,off,size=struct.unpack_from('>4sIII',raw,12+i*16)
  if tag!=b'name':continue
  block=raw[off:off+size]
  _,count,pos=struct.unpack_from('>HHH',block,0)
  for j in range(count):
   platform,encoding,lang,name,size,off=struct.unpack_from('>6H',block,6+j*12)
   if name not in [0,13,14]:continue
   value=block[pos+off:pos+off+size].decode('utf-16-be' if platform in (0,3) else 'macroman','replace')
   yield name,value

def marker(path,b):
 if path.endswith('.ttf'):
  values=list(names(b))
  return 'TTF:' + ','.join(str(k) for k in sorted(set(k for k,v in values)))
 if b'\0' in b: return 'NUL'
 found=[]
 for code,rx in [
  ('S',rb'spdx-license-identifier:'),
  ('L',rb'(lesser|library) general public licen[cs]e|\blgpl\b'),
  ('G',rb'gnu general public licen[cs]e|\bgpl\b'),
  ('A',rb'apache licen[cs]e'),
  ('M',rb'permission is hereby granted|permission to use, copy'),
  ('R',rb'redistribution and use'),
  ('P',rb'public domain'),
  ('Z',rb'altered source versions'),
  ('C',rb'\bcopyright\b'),
  ('N',rb'\blicen[cs]e\b|\blicen[cs]ed\b|\blicen[cs]ing\b'),
  ('B',rb'\bbitstream\b'),
 ]:
  match=re.search(rx,b,re.I)
  if match:found.append(code+str(1+b.count(b'\n',0,match.start())))
 return ','.join(found) or '-'

def group(path):
 if '/tests/' in path:return 'tests'
 if path.startswith('dlls/'):return 'dlls'
 if path.startswith(('libs/','fonts/')):return 'libraries-fonts'
 return 'other'
def generated(b):return int(b'\0' not in b and bool(re.search(rb'generat(ed|ion) (by|from|automatically)|automatically generated|do not edit',b[:4096],re.I)))

rows = {g: ['path\tsha256\tbytes\tmode\tgenerated_hint\tevidence\n']
        for g in ('tests', 'dlls', 'libraries-fonts', 'other')}
seen = set()
with tarfile.open(fileobj=io.BytesIO(archive), mode='r|xz') as tar:
    for member in tar:
        if member.isdir():
            continue
        assert member.isfile() and member.name.startswith('wine-11.0/')
        path = member.name[10:]
        assert path not in seen and '..' not in path.split('/')
        assert not any(c in path for c in '\0\t\r\n')
        seen.add(path)
        body = tar.extractfile(member).read()
        mode = '100755' if member.mode & 0o111 else '100644'
        x = files[path]
        assert (oid(b'blob', body), len(body), mode) == (x['sha'], x['size'], x['mode'])
        rows[group(path)].append(f'{path}\t{sha(body)}\t{len(body)}\t{mode}\t'
                                 f'{generated(body)}\t{marker(path,body)}\n')
assert seen == files.keys() and len(seen) == 11069
for group_name, lines in rows.items():
    expected = (lines[0] + ''.join(sorted(lines[1:], key=lambda l: l.split('\t',1)[0]))).encode()
    assert open(group_name + '.tsv', 'rb').read() == expected
    print(group_name, len(lines)-1, sha(expected))
```
