# SPDX-License-Identifier: MIT
"""Check E04 records and evidence without starting games or contacting publishers."""

import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2] / "tests" / "e04"
FIELDS = {"title", "version", "build_sha256", "channel", "route", "mode", "middleware",
          "middleware_version", "official", "sources", "lab", "concordnt"}

# Reviewed platform statements only. No generic middleware or domain allowlist.
VALVE = "https://store.steampowered.com/app/730/CounterStrike_2/"
EPIC = "https://onlineservices.epicgames.com/news/eac-linux-v2-brings-fortnite-to-linux-in-beta"
RIOT = ["https://www.leagueoflegends.com/en-us/news/game-updates/patch-14-9-notes/",
        "https://www.leagueoflegends.com/en-sg/news/dev/dev-vanguard-x-lol/"]
PUBLIC = {
    ("Counter-Strike 2", "multiplayer"): (
        None, "Steam", "SteamOS/Linux", "VAC", "platform-listed", [VALVE]),
    ("Fortnite", "multiplayer"): (
        None, "Epic Games Launcher", "Linux/Proton", "EAC Linux v2", "conditional-beta", [EPIC]),
    ("Fortnite", "tournament"): (
        None, "Epic Games Launcher", "Linux/Proton", "EAC Linux v2", "unsupported", [EPIC]),
    ("League of Legends", "multiplayer"): (
        "14.9", "Riot Client", "Linux/Lutris/Wine", "Vanguard", "unsupported", RIOT),
}


def require(value, message):
    if not value:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON field {key}")
        result[key] = value
    return result


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(data):
    require(isinstance(data, dict) and set(data) == {"schema", "as_of", "records"}
            and data["schema"] == "e04-1" and data["as_of"] == "2026-12-31",
            "unknown review snapshot")
    require(isinstance(data["records"], list), "records must be an array")
    seen = set()
    for row in data["records"]:
        require(isinstance(row, dict) and set(row) == FIELDS, "missing or unexpected field")
        key = row["title"], row["mode"]
        require(all(isinstance(v, str) and v for v in key) and key not in seen,
                "invalid or duplicate scope")
        seen.add(key)
        require(row["concordnt"] == "unverified" and row["middleware_version"] is None,
                "no ConcordNT approval or middleware build established")
        if key == ("Relay Steps", "offline"):
            check_lab(row)
        else:
            require(key in PUBLIC, "unreviewed title or mode")
            scope = (row["version"], row["channel"], row["route"], row["middleware"],
                     row["official"], row["sources"])
            require(scope == PUBLIC[key], "statement, scope or publisher evidence changed")
            require(row["lab"] is None and row["build_sha256"] is None,
                    "publisher statements cannot establish measured results or build hashes")
    require(seen == set(PUBLIC) | {("Relay Steps", "offline")}, "incomplete snapshot")


def check_lab(row):
    require(row["version"] == "1.0" and row["channel"] == "original fixture"
            and row["route"] == "Windows x64/Wine 11.0" and row["middleware"] is None
            and row["official"] is None and row["sources"] == [], "wrong offline scope")
    lab = row["lab"]
    require(isinstance(lab, dict) and set(lab) == {
        "system", "result", "source_sha256", "runner_sha256", "transcript_sha256", "archive_sha256"
    }, "missing or unexpected lab evidence")
    require(lab["system"] == "Ubuntu Base 26.04.1 amd64 / 7.3.0-23-generic / QEMU TCG offline" and lab["result"] == "4/4 scripted cases",
            "unverified lab conditions")
    require(lab["source_sha256"] == digest(LAB / "relay.c") and
            lab["runner_sha256"] == digest(LAB / "run.sh"), "fixture changed")
    path = LAB / "observed.txt"
    require(digest(path) == lab["transcript_sha256"] == "29a54d2f3e2f22d4432fee02a6bbf787af59732c10516fd87b5a8b3109e3b2a7",
            "reviewed transcript required")
    lines = path.read_text(encoding="ascii").splitlines()
    for sha, name in ((row["build_sha256"], "relay.exe"), (lab["source_sha256"], "/lab/e04/relay.c"),
                      (lab["runner_sha256"], "/lab/e04/run.sh"),
                      (lab["archive_sha256"], "evidence.tar.gz")):
        require(f"{sha}  {name}" in lines, f"unmatched digest for {name}")


def self_test(data):
    records = {(r["title"], r["mode"]): r for r in data["records"]}
    game = records["Relay Steps", "offline"]
    beta = records["Fortnite", "multiplayer"]
    excluded = records["Fortnite", "tournament"]
    cases = [
        (game, "build_sha256", None), (game, "mode", "multiplayer"),
        (game["lab"], "result", "all games supported"), (game["lab"], "runner_sha256", "0" * 64),
        (beta, "sources", []), (beta, "sources", [VALVE]), (beta, "version", "current"),
        (beta, "lab", game["lab"]), (beta, "concordnt", "supported"),
        (excluded, "official", beta["official"]),
    ]
    for row, field, bad in cases:
        original = row[field]
        try:
            row[field] = bad
            validate(data)
        except ValueError:
            pass
        else:
            raise RuntimeError(f"accepted incorrect {field}")
        finally:
            row[field] = original
    print(f"{len(cases)} invalid records rejected")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    data = json.loads((HERE / "registry.json").read_text(encoding="utf-8"), object_pairs_hook=unique)
    validate(data)
    if args.self_test:
        self_test(data)
    for row in data["records"]:
        status = row["official"] if row["lab"] is None else row["lab"]["result"]
        print(row["title"], row["version"] or "unknown version", row["route"], row["mode"], status,
              "ConcordNT unverified", sep=" | ")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(f"Invalid registry: {error}") from None
