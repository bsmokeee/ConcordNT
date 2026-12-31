# E04 · Gaming compatibility registry

[Issue #31](https://github.com/bsmokeee/ConcordNT/issues/31) · Snapshot `e04-1` · 2026-12-31

**No commercial title or multiplayer session is verified on ConcordNT.** I measured one original offline title in a disposable Linux lab. The other rows record what publishers say about specific routes. The [registry](registry.json) keeps those statements separate from the lab result and ConcordNT status.

| Title and version | Route and mode | Evidence at this review |
| --- | --- | --- |
| Relay Steps 1.0 | Windows x64 on Wine 11.0, offline | [Four scripted cases passed](../../../tests/e04/observed.txt) in the lab. No network play. |
| Counter-Strike 2, build unknown | SteamOS/Linux, multiplayer | [Valve](https://store.steampowered.com/app/730/CounterStrike_2/) lists Linux requirements and VAC. This establishes a platform listing only. Eligibility for a particular protected session remains unverified. |
| Fortnite, build unknown | Epic Games Launcher, Windows via Proton, ordinary multiplayer | [Epic’s December 2 announcement](https://onlineservices.epicgames.com/news/eac-linux-v2-brings-fortnite-to-linux-in-beta) describes a conditional Linux beta with EAC Linux v2. Distribution and security requirements apply. |
| Fortnite, build unknown | Same route, tournaments | [Epic’s tournament FAQ](https://onlineservices.epicgames.com/news/eac-linux-v2-brings-fortnite-to-linux-in-beta) excludes this mode from that beta. |
| League of Legends 14.9 | Riot Client, Linux via Lutris/Wine, multiplayer | [Riot’s patch notes](https://www.leagueoflegends.com/en-us/news/game-updates/patch-14-9-notes/) identify Vanguard enforcement. Its [Linux answer](https://www.leagueoflegends.com/en-sg/news/dev/dev-vanguard-x-lol/) rules out that Wine route. This is a historical patch scope. |

## How to read and update a record

`version` is the title’s published version when established. `build_sha256` identifies an exact measured executable. A patch name alone does not identify every build. A null value means the field is unknown or inapplicable. In particular, a middleware family name such as EAC Linux v2 does not identify an installed component build. Never treat missing versions as wildcards.

- `official` describes the cited publisher scope. A platform listing grants no session approval. A conditional beta applies only to the published route, mode and requirements. An explicit exclusion is recorded as unsupported. An absent title, newer patch or different mode remains unverified.
- `lab` records measured behavior of a specific executable in a named environment. A null result means no test. The [E01](../../../tests/e01/README.md) and [E02](../../../tests/e02/README.md) graphics studies inform the environment. Neither qualifies a game.
- `concordnt` stays unverified in this snapshot. Keep [middleware, publisher and exact system decisions](../../VENDOR-REQUIREMENTS.md) separate. An official title-level statement, lab pass or successful launch cannot substitute for any missing authorization.

For a new snapshot, retain the old evidence in version control. Review the exact title, build, channel, operating system image, kernel, runtime, middleware build and mode. Split records when any varies. Record dates, settings, controls, failures, reproduction steps and the scope and source of any permission. Keep accounts, personal paths and session data out. An authorized evaluation of protected play needs separate vendor and owner permission. I accessed only public publisher documents for those rows.

Run `python3 -B docs/compatibility/games/validate.py --self-test` from the repository root. The [offline validator](validate.py) pins this snapshot’s reviewed combinations, citations and transcript. It checks the sources against measured hashes and rejected ten altered records, including a swapped publisher, an unsupported tournament promoted to beta and a copied lab result. It cannot confirm that online terms remain current. Review sources again before any change, update the snapshot and checks together, then obtain independent review. This does not promote [A06](../README.md) rows or authorize a [G02 release manifest](https://github.com/bsmokeee/ConcordNT/issues/32).

## Offline evidence

I wrote [Relay Steps](../../../tests/e04/relay.c) and its [runner](../../../tests/e04/run.sh) as original MIT fixtures. The player has six turns to light both relays and reach the exit. I used scripted standard input. The runner compares every winning turn and checks the final result and exit status on all four paths.

| Input | Expected and observed | Exit |
| --- | --- | --- |
| `ENNEES` | Both lights, exit reached | 0 |
| `EEENSN` | Missed second light, six turns used | 1 |
| `W` | Outside the board | 2 |
| `X` | Invalid move | 3 |

The timeout in the second row is the game’s turn limit. A process timeout fails the runner. These checks cover console input, game state, output and exit status only. I made no graphics, latency, device, Windows parity or multiplayer measurements.

Use a fresh disposable guest matching the [E01 setup and pins](../../../tests/e01/README.md#reproduction) and [B01 Wine inputs](../../experiments/b01-console-launch.md#reproduction-inputs). I used QEMU TCG, Ubuntu Base 26.04.1 amd64, Linux 7.3.0-23-generic, GCC 13-posix and Wine 11.0. E01 records the distribution and toolchain provenance. No network card, shared host folders, physical devices, user profiles or credentials. Xvfb supplies a private display. The VM provides isolation.

Stage LF copies of the two source files under `/lab/e04` and the verified Wine package at `/lab/wine.deb` as administrator-owned inputs. Run as E01’s unprivileged user with its clean environment and empty private home, inside the guest only. Discard the guest afterwards, including on failure.

```bash
set -eu
sha256sum /lab/e04/relay.c /lab/e04/run.sh
bash -n /lab/e04/run.sh
uname -r
mkdir -m700 "$HOME/winelab" "$HOME/stock"
dpkg-deb -x /lab/wine.deb "$HOME/stock"
export CONCORDNT_WINE_BIN="$HOME/stock/opt/wine-stable/bin"
export HOME="$HOME/winelab" E04_GUEST=isolated
cd "$HOME"
"$CONCORDNT_WINE_BIN/wine" --version
x86_64-w64-mingw32-gcc-posix --version | head -1
timeout -k 8 565 xvfb-run -a -s "-screen 0 640x480x24 -nolisten tcp" \
    /bin/bash /lab/e04/run.sh
```

I checked two identical PE builds, the 122 base plus 107 additional package records, empty package audits, loopback-only networking and guest exit zero. The published transcript retains nonempty result lines with LF endings and omits shell tracing. I appended the SHA-256 of the local evidence archive to identify this run. That archive can differ between runs. No proprietary material or executable is included.
