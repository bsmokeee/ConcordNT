# SPDX-License-Identifier: MIT
"""Read-only counters for a trusted launcher's small, explicit list of tasks."""
from dataclasses import dataclass
import errno
import os
import select
import time


HZ = os.sysconf("SC_CLK_TCK")
CPUS = os.cpu_count()
GONE = (errno.ENOENT, errno.ESRCH)


@dataclass(frozen=True)
class Sample:
    state: str
    at: int | None = None
    ticks: int | None = None
    cpu: float | None = None
    pss: int | None = None
    rss: int | None = None


def memory(data):
    values = {}
    for line in data.splitlines():
        key, _, raw = line.partition(b":")
        if key in (b"Pss", b"Rss"):
            amount, unit = raw.split()
            if unit == b"kB" and amount.isdigit():
                values[key] = int(amount)
    return values.get(b"Pss"), values.get(b"Rss")


def counter(data):
    # comm can include spaces and closing parentheses. Discard it entirely.
    tail = data.rsplit(b") ", 1)[1].split()
    return tail[0], int(tail[19]), int(tail[11]) + int(tail[12])


def owned(fd):
    return os.fstat(fd).st_uid == os.geteuid()


def read(fd, field):
    child = os.open(field, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=fd)
    with os.fdopen(child, "rb") as stream:
        return stream.read(65536)


class Task:
    """Open once while the launcher holds the child. Never reopen a numeric PID."""

    def __init__(self, pid):
        self.fd = None
        self.pidfd = None
        self.start = None
        self.previous = None
        try:
            self.fd = os.open(f"/proc/{pid}", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            if not owned(self.fd):
                raise PermissionError
            self.pidfd = os.pidfd_open(pid)
            _, self.start, _ = counter(read(self.fd, "stat"))
        except OSError as exc:
            self.close("Exited" if exc.errno in GONE else "Inaccessible")
        except (ValueError, IndexError):
            self.close("Inaccessible")

    def close(self, state="Exited"):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
        if self.pidfd is not None:
            os.close(self.pidfd)
            self.pidfd = None
        self.previous = None
        self.terminal = Sample(state)
        return self.terminal

    def current(self):
        # Once reaped, the directory may lose its original owner. Check exit
        # on the pinned process first, without reading any more counters.
        poller = select.poll()
        poller.register(self.pidfd, select.POLLIN)
        if poller.poll(0):
            return None
        if not owned(self.fd):
            raise PermissionError
        state, start, ticks = counter(read(self.fd, "stat"))
        if state in (b"X", b"Z") or start != self.start:
            return None
        return ticks

    def sample(self):
        if self.fd is None:
            return self.terminal
        try:
            if self.current() is None:
                return self.close()
            try:
                pss, rss = memory(read(self.fd, "smaps_rollup"))
            except (OSError, ValueError):
                pss = rss = None
            ticks = self.current()
            at = time.monotonic_ns()
            if ticks is None:
                return self.close()
        except OSError as exc:
            return self.close("Exited" if exc.errno in GONE else "Inaccessible")
        except (ValueError, IndexError):
            return self.close("Inaccessible")

        old = self.previous
        cpu = None
        if old and CPUS and at > old.at and ticks >= old.ticks:
            cpu = 100 * (ticks - old.ticks) * 1e9 / ((at - old.at) * HZ * CPUS)
        self.previous = Sample("Running", at, ticks, cpu, pss, rss)
        return self.previous


def group(samples):
    # Sum only the currently live set. One unavailable member invalidates
    # the affected column. Never sum RSS, which can count shared pages twice.
    if any(s.state == "Inaccessible" for s in samples):
        return Sample("Inaccessible")
    live = [s for s in samples if s.state == "Running"]
    if not live:
        return Sample("Exited")

    def total(field):
        values = [getattr(s, field) for s in live]
        return None if None in values else sum(values)

    state = "Running" if len(live) == len(samples) else f"{len(live)} running"
    return Sample(state, cpu=total("cpu"), pss=total("pss"))


class Roster:
    """One registration per process. Group and row labels are fixed by the caller."""

    def __init__(self, entries):
        self.tasks = {}
        self.groups = {}
        seen = set()
        if not os.geteuid() or os.getuid() != os.geteuid():
            raise PermissionError("Use an ordinary account")
        entries = list(entries)
        if not 1 <= len(entries) <= 64:
            raise ValueError("Expected 1 to 64 fixture registrations")
        for key, title, label, pid in entries:
            if key in self.tasks or type(pid) is not int or pid <= 0 or pid in seen:
                self.close()
                raise ValueError("Invalid or repeated registration")
            seen.add(pid)
            self.tasks[key] = Task(pid)
            self.groups.setdefault(title, {})[key] = label

    def sample(self):
        return {key: task.sample() for key, task in self.tasks.items()}

    def close(self):
        for task in self.tasks.values():
            task.close()
