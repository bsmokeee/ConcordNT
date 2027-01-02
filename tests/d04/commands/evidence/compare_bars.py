# SPDX-License-Identifier: MIT
"""Compare saved guest traces. Never follow paths inside a trace."""
import argparse
from pathlib import Path
import re
import runpy


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def inputs(trace):
    files = re.findall(r"^([0-9a-f]{64})  /lab/(\S+)$", trace, re.M)
    require(len(files) == len({name for _, name in files}) == 49, "staged file list")
    images = re.findall(r"^SHA-256 of (qemu|root|kernel|D09 inputs|D13 inputs) ([0-9a-f]{64})$",
                        trace, re.M)
    require(len(images) == len(dict(images)) == 5, "guest inputs")
    return sorted(files), dict(images)


def measure(trace, scale, *, wide=False):
    mode, size, screen = ("wide", "1920x1080", 1920) if wide else ("compact", "1280x720", 1280)
    require(trace.endswith("D04 installed pair passed\nB01_EXIT=0\n"), "incomplete guest")
    require(re.findall(r"^Geometry and scale (.+)$", trace, re.M) == [size + " " + scale], "display")

    def rows(pattern):
        return re.findall("^PASS " + pattern + "$", trace, re.M)

    def numbers(pattern):
        return [tuple(map(int, row)) for row in rows(pattern)]

    pairs = rows(r"paired layout (\S+) (\S+) (\w+ \w+) text and bar px (\d+) (\d+) both directions")
    require([row[:3] for row in pairs] ==
            [(size, scale, "Sprout Pebble"), (size, scale, "Pebble Sprout")], "paired launch orders")
    require(pairs[0][3:] == pairs[1][3:], "size changed with launch order")
    text, width = map(int, pairs[0][3:])
    groups = numbers(mode + r" bar (\d+) buttons, margins px (\d+) (\d+)")
    require([n for n, _, _ in groups] == [5, 9, 7, 9, 8, 8, 9, 9], "bar layouts")
    edges = numbers(r"desktop edge width and gap px (\d+) (\d+)")
    notices = numbers(r"notification width and gap (\d+) (\d+)")
    clocks = numbers(r"clock layout (\d+) (\d+) (\d+) (\d+)")
    require(len(edges) == len(notices) == len(clocks) == len(groups), "missing edge measurements")
    tray = numbers(r"(?:Sound|More icons) width and room (\d+) (\d+)")
    require(not tray or len(tray) == 2 * len(groups), "missing tray measurements")
    spare = []
    for i, (_, left, right) in enumerate(groups):
        require(min(left, right) >= 0 and abs(left - right) <= 1, "off-center group")
        if i in (1, 3):
            require(screen - left - right == width, "paired width")
        edge, gap = edges[i]
        notice, measured = notices[i]
        visible, clock, room, _ = clocks[i]
        require(min(edge, notice, clock) > 0 and gap == measured == right - edge, "edge gap")
        require(visible == 1 and room == gap - notice - 2 and room >= clock + 2, "clock fit")
        available = room - clock - 2
        for button, measured in tray[2 * i:2 * i + 2]:
            require(measured == available and measured >= button + 4, "tray fit")
            available -= button + 2
        spare.append(available)

    focus = rows(r"focus border (.+?) (\d+) pixels, minimum ([\d.]+)")
    names = [name for name, _, _ in focus]
    require(len(focus) == 10 and {"Search", "Task View", "Close Pebble"} <= set(names), "focus cues")
    require(all(int(n) > 0 and float(ratio) >= 3 for _, n, ratio in focus), "focus contrast")
    tabs = rows(r"Tab and reverse, both exits, (.+)")
    require(len(tabs) == sum(walk for _, _, _, walk in clocks) == 5, "Tab walks")
    search = rows(r"Search button (\w+ \w+) cancel and return (\d+) (\d+)")
    require([(method, count) for method, count, _ in search] ==
            [("pointer Sprout", "0"), ("keyboard Sprout", "2"), ("keyboard Pebble", "2")],
            "Search checks")
    view = rows(r"Task View button hover, click, Escape, Tab, Enter and Space (\w+) (\d+)")
    require([name for name, _ in view] == ["Sprout", "Pebble"], "Task View checks")
    sizes = {int(row[-1]) for row in search + view}
    require(len(sizes) == 1 and min(sizes) >= 24 * float(scale), "icon button widths")
    for marker in ("unsaved note, same buffer, line 2 offset 10 to 11", "eleven launches, all three removals"):
        require(len(rows(marker)) == 1, marker)
    return (names, tabs), (text, width, min(sizes), min(spare), min(float(r) for _, _, r in focus))


def compare(small, large):
    require(inputs(small) == inputs(large), "different staged files or guest inputs")
    first, small_values = measure(small, "1")
    second, large_values = measure(large, "1.5")
    require(first == second, "different focus samples or Tab order")
    return small_values, large_values


def compare_grid(compact100, compact150, wide100, wide150):
    baseline = inputs(compact100)
    focus, first = measure(compact100, "1")
    values = [first]
    for trace, scale, wide in ((compact150, "1.5", False), (wide100, "1", True), (wide150, "1.5", True)):
        require(inputs(trace) == baseline, "different staged files or guest inputs")
        checks, result = measure(trace, scale, wide=wide)
        require(checks == focus, "different focus samples or Tab order")
        values.append(result)
    for narrow, broad in zip(values[:2], values[2:]):
        require(narrow[:3] == broad[:3], "different control sizes at the same scale")
        require(broad[3] - narrow[3] == 320, "unexpected spare space on wider display")
    return values


def compare_hints(traces):
    """Compare the unwrapped control and the same centered, wrapped hint."""
    compact = {}
    for name, trace in traces.items():
        screen = 1280 if name.startswith("compact") else 1920
        rows = [s for s in trace.splitlines() if s.startswith(("PASS German", "PASS paired layout"))]
        require(len(rows) == 10 and rows[:4] == rows[5:9], "hint records differ by launch order")
        require(rows[3] == "PASS German icon labels, Tab and reverse, Escape, hover and Search return"
                and all(rows[i].startswith("PASS paired layout ") for i in (4, 9)), "hint walkthrough")
        for shortcut, row in zip(("S", "Tab", "E"), rows):
            match = re.fullmatch(rf"PASS German hint Win\+{shortcut} single x/w (-?\d+) (\d+) "
                                 r"wrapped x/w/h (\d+) (\d+) (\d+)", row)
            require(match, "hint or shortcut missing")
            old, width, left, wrapped, height = map(int, match.groups())
            require(0 < wrapped < width and left + wrapped <= screen and height > 0, "hint fit")
            center = left + wrapped // 2
            require(center == old + width // 2, "hint center")
            if name == "compact150" and shortcut == "S":
                require(old < 0, "missing clipped Search control")
            key = name[-3:], shortcut
            # Glyph widths can differ across displays. The center must
            # still follow the icon and the wrapped height must agree.
            position = center - screen // 2, height
            if screen == 1280:
                compact[key] = position
            else:
                require(compact[key] == position, "hint moved or changed height at the same scale")


def compare_focus(reference, current, *, installed=False):
    # Compare the unchanged samples across boots. The status area has
    # no measured baseline, so check it against the target separately.
    previous = re.findall(r"^PASS focus border (.+?) (\d+) pixels, minimum ([\d.]+)$", reference, re.M)
    measured = re.findall(r"^PASS focus border (.+?) (\d+) pixels, minimum ([\d.]+)$", current, re.M)
    require(len(previous) == len(measured) == 10, "missing focus control")
    for old, new in zip(previous, measured):
        require(old[:2] == new[:2] and float(old[2]) == 4.49 and 7 <= float(new[2]) <= 21,
                "focus control or contrast changed")
    rows = [s for s in current.splitlines() if s.startswith(("PASS status focus", "PASS Win+B arrows"))]
    controls = ["Clock", "Notifications", "Show desktop"]
    panels = "both panels"
    if installed:
        controls[1:1] = ["Sound", "More icons"]
        panels = "Sound, notifications, calendar"
        walk = re.compile(r"^PASS Tab and reverse, both exits, .+$", re.M)
        expected = [s.replace(" / Clock /", " / More icons / Sound / Clock /") for s in walk.findall(reference)]
        require(len(expected) == 5 and walk.findall(current) == expected, "unexpected tray Tab order")
    n = len(controls)
    require(len(rows) == 2 * (n + 1) and rows[:n] == rows[n + 1:-1],
            "status focus records differ by launch order")
    for end, pair in ((n, "Sprout Pebble"), (-1, "Pebble Sprout")):
        require(rows[end] == f"PASS Win+B arrows, {panels}, Escape and Tab {pair}", "status order")
    for control, row in zip(controls, rows):
        match = re.fullmatch(rf"PASS status focus border {control} (\d+) pixels, minimum ([\d.]+)", row)
        require(match and int(match[1]) > 0 and 7 <= float(match[2]) <= 21, "status focus contrast")


def regular(path):
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(f"Expected a regular file for {path.name}")
    return path


def check_installed(traces):
    # With Python -I the script directory is outside the import path.
    sibling = Path(__file__).resolve().with_name("verify_pair.py")
    check = runpy.run_path(str(regular(sibling)))["check_record"]
    headings, archives, builds = set(), set(), set()
    for name, trace in traces.items():
        try:
            _, heading, archive, build = check(trace)
        except ValueError as error:
            raise ValueError(f"{name}: {error}") from error
        require(archive not in archives, f"{name}: reused evidence archive reference")
        headings.add(heading)
        archives.add(archive)
        builds.add(build)
    require(len(headings) == 1 and len(archives) == 4, "expected four runs of the same study")
    require(len(builds) == 1, "fixture outputs or Orbit payload records differ across displays")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--installed", action="store_true",
                        help="Check the current installed desktop traces against this checkout and each other")
    choice.add_argument("--local-folder", action="store_true", help="Compare the installed Local AppData runs")
    choice.add_argument("--display-grid", nargs="?", choices=("display", "labels", "contrast"),
                        const="display", help="Compare a recorded four-display workflow")
    args = parser.parse_args()
    here = Path(__file__).resolve().parent

    def read(name):
        return regular(here.parent / name).read_text(encoding="utf-8")

    grid = "taskbarevents" if args.installed else args.display_grid
    if grid:
        labels = ("compact100", "compact150", "wide100", "wide150")
        traces = {name: read(f"{grid}-{name}.txt") for name in labels}
        if args.installed:
            check_installed(traces)
        measurements = compare_grid(*traces.values())
        if args.installed or grid in ("labels", "contrast"):
            compare_hints(traces)
        if args.installed or grid == "contrast":
            controls = [read(f"labels-{name}.txt") for name in labels]
            # Both tray buttons take 24 scaled pixels plus a fixed two-pixel gap each.
            added = (52, 76, 52, 76) if args.installed else (0, 0, 0, 0)
            for before, after, used in zip(compare_grid(*controls), measurements, added):
                require(before[:3] == after[:3] and before[3] - after[3] == used, "taskbar dimensions changed")
            for reference, current in zip(controls, traces.values()):
                compare_focus(reference, current, installed=args.installed)
    else:
        labels = ("100%", "150%")
        small, large = (("local-folder-100.txt", "local-folder.txt") if args.local_folder
                        else ("bar-100.txt", "search-button.txt"))
        measurements = compare(read(small), read(large))
    if args.installed:
        print("PASS installed desktop, four traces match this checkout and the display checks")
    heading = "min-focus-change-ratio" if args.installed else "min-focus-ratio"
    print("Scale  Sprout-px  group-px  icon-button-px  spare-px ", heading)
    for label, values in zip(labels, measurements):
        print(label, *values, sep="    ")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from None
