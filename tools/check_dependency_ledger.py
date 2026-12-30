#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check the upstream registry and primary evidence ledger offline."""

import argparse
import json
import re
import sys
from pathlib import Path


DOCS = Path(__file__).resolve().parents[1] / "docs"


def load_document(path):
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"{path}: {exc}") from exc
    if not isinstance(document, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return document


def text(row, field, location):
    value = row.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{location}.{field}: expected a nonempty string")
    return value


def by_name(document, path):
    projects = document.get("projects")
    if not isinstance(projects, list):
        raise ValueError(f"{path}: expected a projects array")
    index = {}
    for i, project in enumerate(projects):
        location = f"{path}: projects[{i}]"
        if not isinstance(project, dict):
            raise ValueError(f"{location}: expected an object")
        name = text(project, "name", location)
        if name in index:
            raise ValueError(f"{location}: duplicate name {name!r}")
        index[name] = project
    return index


def check_evidence(project, location):
    snapshot = project.get("evidence_revision")
    if not isinstance(snapshot, dict):
        raise ValueError(f"{location}.evidence_revision: expected an object")
    sha = text(snapshot, "sha", f"{location}.evidence_revision")
    if not re.fullmatch(r"[0-9a-fA-F]{40}", sha):
        raise ValueError(f"{location}.evidence_revision.sha: expected 40 hex characters")
    repository = text(snapshot, "repository", f"{location}.evidence_revision")

    # Additional sources and revisions have their own provenance.
    records = project.get("evidence")
    if not isinstance(records, list) or not records:
        raise ValueError(f"{location}.evidence: expected at least one primary record")
    for i, record in enumerate(records):
        where = f"{location}.evidence[{i}]"
        if not isinstance(record, dict):
            raise ValueError(f"{where}: expected an object")
        path = text(record, "path", where)
        if any(part in ("", ".", "..") for part in path.split("/")) or "\\" in path:
            raise ValueError(f"{where}.path: expected a repository-relative file path")
        if record.get("revision") != sha:
            raise ValueError(f"{where}.revision: expected evidence_revision.sha {sha}")
        expected = f"{repository}/blob/{sha}/{path}"
        if record.get("url") != expected:
            raise ValueError(f"{where}.url: expected snapshot and path {expected}")
    return len(records)


def check(upstreams_path, ledger_path):
    upstreams = by_name(load_document(upstreams_path), upstreams_path)
    ledger = load_document(ledger_path)
    projects = by_name(ledger, ledger_path)
    for name in upstreams:
        if name not in projects:
            raise ValueError(f"{ledger_path}: missing project {name!r}")

    total = 0
    for name, project in projects.items():
        if name not in upstreams:
            raise ValueError(f"{ledger_path}: extra project {name!r}")
        location = f"{ledger_path}: {name}"
        url = text(upstreams[name], "url", f"{upstreams_path}: {name}")
        if project.get("upstream_url") != url:
            raise ValueError(f"{location}.upstream_url: expected registry URL {url}")
        for field, table in (
            ("status", "status_definitions"),
            ("obligation_profile", "obligation_profiles"),
        ):
            value = text(project, field, location)
            definitions = ledger.get(table)
            if not isinstance(definitions, dict) or value not in definitions:
                raise ValueError(f"{location}.{field}: {value!r} is undefined in {table}")
        total += check_evidence(project, location)
    return len(projects), total


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstreams", type=Path, default=DOCS / "upstreams.json")
    parser.add_argument("--ledger", type=Path, default=DOCS / "dependency-ledger.json")
    args = parser.parse_args(argv)
    try:
        projects, records = check(args.upstreams, args.ledger)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 1
    print(f"OK: {projects} projects, {records} primary evidence records")
    return 0


if __name__ == "__main__":
    sys.exit(main())
