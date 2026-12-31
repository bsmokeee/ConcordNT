# SPDX-License-Identifier: MIT
"""Check private synthetic output. All cluster offsets in this corpus are BMP."""
import os
from pathlib import Path
import struct
import sys
import zlib


WIDTH, STEP = 360, 72
ORDER = "sq sq-marks de de-marks ru isolated mixed zh ja zh-auto ja-auto zh-pick ja-pick missing".split()
PRIMARY = "DejaVu Sans"
CJK = "NotoSansCJK-Regular.ttc"
FACES = {PRIMARY: ("DejaVuSans.ttf", 0)}
FACES.update({"Noto Sans CJK " + code: (CJK, n)
              for n, code in enumerate(("JP", "KR", "SC", "TC", "HK"))})


def chunk(name, payload):
    return (struct.pack(">I", len(payload)) + name + payload +
            struct.pack(">I", zlib.crc32(name + payload)))


def proof(native, windows):
    # Keep every pixel at native resolution. The separator is outside the cells.
    data = bytearray()
    for a, b in zip(native, windows, strict=True):
        for i in range(0, len(a), WIDTH):
            data.extend(b"\0" + a[i:i + WIDTH] + b"\xce" + b[i:i + WIDTH])
        data.extend(b"\0" + b"\xce" * (2 * WIDTH + 1))
    hdr = struct.pack(">IIBBBBB", 2 * WIDTH + 1, (STEP + 1) * len(ORDER), 8, 0, 0, 0, 0)
    Path("comparison.png").write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", hdr) +
                                       chunk(b"IDAT", zlib.compress(data, 9)) + chunk(b"IEND", b""))


def frames(name):
    source = Path(name + ".gray").read_bytes()
    size = WIDTH * STEP
    assert len(source) == size * len(ORDER)
    return [source[start:start + size] for start in range(0, len(source), size)]


def trace(name):
    lines = Path(name + ".tsv").read_text(encoding="utf-8").splitlines()
    print(lines[0])
    rows = {}
    for line in lines[1:]:
        kind, *args = line.split("\t")
        if kind == "CASE":
            key, loc, text, request, alternate = args
            assert key not in rows and all(ord(c) <= 0xffff for c in text)
            spans, items = [], []
            rows[key] = ((loc, text, request, alternate), spans, items)
        elif kind == "RUN":
            offset, length, level, family, path, index = args
            start, end = int(offset), int(offset) + int(length)
            assert 0 <= start < end <= len(text), (key, line)
            # Accept the two fixed fixture files, never a platform substitution.
            path = path.replace("\\", "/").removeprefix("Z:")
            file, face = FACES[family]
            assert (path, int(index)) == ("/home/a04/fonts/" + file, face), line
            spans.extend(range(start, end))
        elif kind == "MAP":
            assert name == "windows" and args[0] in ("cmap", "cluster")
            assert len(args) == 1 + end - start
        elif kind == "HIT_UNSUPPORTED":
            assert name == "windows" and key == "mixed" and args == ["80004001"]
            print("UNSUPPORTED", name, "HitTestTextPosition", args[0])
        elif kind == "HIT":
            assert name == "windows" and key == "mixed" and len(args) == 3
        else:
            assert kind == "GLYPH", line
            pos, gid, missing, center, width = args
            assert start <= int(pos) < end and float(width) >= 0, line
            unknown = int(gid) == 0 or (name == "native" and bool(int(gid) & 0x10000000))
            assert int(missing) == int(unknown)
            items.append((int(pos), int(gid), unknown, float(center), float(width),
                          family, int(level)))
    assert list(rows) == ORDER
    return rows


def ink(cell, x0, x1):
    return sum(px < 192 for y in range(STEP)
               for px in cell[y * WIDTH + x0:y * WIDTH + x1])


def check(name, rows, cells):
    for n, (key, ((loc, text, request, alternate), spans, items)) in enumerate(rows.items()):
        cell = cells[n]
        assert sorted(spans) == list(range(len(text))) and items, key
        assert min(cell[:WIDTH] + cell[-WIDTH:]) == 255, key
        assert ink(cell, 0, 2) == ink(cell, WIDTH - 2, WIDTH) == 0, key
        assert ink(cell, 0, WIDTH) > 20, key
        # Some shapers combine an accent and its base into one glyph.
        by_pos = {item[0]: item for item in items if item[4] > 0}
        for pos, ch in enumerate(text):
            if ch not in "\u0327\u0308 ":
                assert pos in by_pos, (key, pos)
                _, _, _, center, width, _, _ = by_pos[pos]
                assert 0 < center < WIDTH
                assert ink(cell, max(0, round(center - width / 2) + 1),
                           min(WIDTH, round(center + width / 2) - 1)) > 2, (key, pos)
        missing = [g[0] for g in items if g[2]]
        if key.endswith("-auto"):
            assert missing in ([], [1]), key
            assert by_pos[0][5] == by_pos[2][5] == PRIMARY
            middle = by_pos[1][5]
            assert missing or middle in FACES and middle != PRIMARY
            print("AUTO", key, loc, middle, "missing" if missing else "covered")
        else:
            assert missing == ([1] if key == "missing" else []), (key, missing)
            for pos, _, unknown, _, _, family, _ in items:
                if not unknown:
                    assert family == (alternate if alternate != "-" and pos == 1 else request), key
        order = [pos for pos, *_ in sorted(by_pos.values(), key=lambda g: g[3])
                 if text[pos] != " "]
        if key == "mixed":
            expected = [0, 5, 6, 3, 2, 8]
            if order != expected:
                # Track this exact discrepancy separately from joining and ink.
                assert name == "windows" and order == [0, 3, 2, 5, 6, 8], order
                print("MISMATCH", name, key, "expected", expected, "observed", order)
            else:
                print("ORDER", name, key, order)
            alone = rows["isolated"][2][0][1]
            assert len({alone, by_pos[2][1], by_pos[3][1]}) == 3
            assert all(by_pos[i][6] % 2 == (i in (2, 3)) for i in order)
            # A joined stroke crosses the boundary of the two adjacent behs.
            x = round(by_pos[3][3] + by_pos[3][4] / 2)
            assert any(max(cell[y * WIDTH + x - 1:y * WIDTH + x + 2]) < 192 for y in range(STEP))
        else:
            assert order == sorted(order), key
        print("CHECK", name, key, "ink", ink(cell, 0, WIDTH), "missing", missing)
    for first in (0, 2):
        delta = sum(abs(a - b) for a, b in zip(cells[first], cells[first + 1]))
        reference = sum(255 - x for x in cells[first])
        assert delta * 20 < reference, (name, ORDER[first], delta, reference)
        print("ACCENTS", name, ORDER[first], "absolute pixel delta", delta, "ink mass", reference)


def main():
    assert __debug__ and sys.flags.isolated and os.getuid() == 1208
    assert "concordnt.d17=1" in Path("/proc/cmdline").read_text().split()
    assert Path.cwd() == Path("/home/a04/rebuild")
    frames_a, frames_b = frames("native"), frames("windows")
    proof(frames_a, frames_b)
    a, b = trace("native"), trace("windows")
    assert all(a[key][0] == b[key][0] for key in ORDER)
    check("native", a, frames_a)
    check("windows", b, frames_b)


if __name__ == "__main__":
    main()
