# SPDX-License-Identifier: MIT
"""Verify a flat D08 staging directory before creating the offline guest."""
import hashlib
from pathlib import Path
import sys


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(inputs):
    manifest = Path(__file__).with_name("ubuntu-extra.tsv")
    if digest(manifest) != "ddd1bbe8754921ef4ff5338f4b955100aaa0a4827c594e91e4b75fc2ead3db43":
        raise ValueError("changed D08 package lock (use LF)")
    expected = {
        "filediff.rs": "266d97cbc8abac7a1d39c67e2a0b95748afeca6b30a41524f6fc0c521ef40d11",
        "LICENSE": "38d886dd688e01bb99f248997323abeac0643f801de267d841d019d1b9741179",
    }
    for line in manifest.read_text(encoding="utf-8").splitlines():
        name, _, _, _, _, _, sha, _ = line.split("\t")
        expected[name + ".deb"] = sha
    if inputs.is_symlink() or {p.name for p in inputs.iterdir()} != expected.keys():
        raise ValueError("expected only eight packages, filediff.rs and LICENSE")
    for name, sha in expected.items():
        path = inputs / name
        if path.is_symlink() or not path.is_file() or digest(path) != sha:
            raise ValueError("rejected input " + name)
    print("D08 input hashes verified")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify.py INPUT_DIRECTORY")
    verify(Path(sys.argv[1]))
