"""
Timing of the plugin's own work, printed to IDA's output window.

Each module makes its own `Perf`, off until enabled:

    PERF = Perf()            # off
    PERF = Perf().enable()   # on

An enabled one prints:

- startup steps and notes, right away
- any single call that takes at least SLOW_MS, as it happens
- every REPORT_MS, a summary per measured name since the last one
  (calls, total and longest time), busiest first; nothing when idle

The summary timer is shared by every Perf, started on the first measurement
of an enabled one; `Perf.stop_all()` stops it (plugin unload).
"""

import sys
import time
from contextlib import contextmanager
from typing import ClassVar, Self

from PySide6.QtCore import QTimer

REPORT_MS = 5000
SLOW_MS = 16.0  # one frame at 60 Hz
PREFIX = "catppuccin perf:"


class Perf:
    _active: ClassVar[list[Perf]] = []  # enabled instances, reported by the timer
    _timer: ClassVar[QTimer | None] = None

    def __init__(self, name: str | None = None):
        """`name` labels the output; defaults to the calling module's name."""
        if name is None:
            name = str(sys._getframe(1).f_globals.get("__name__", "?"))  # pyright: ignore[reportPrivateUsage]
        self.name: str = name
        self.enabled: bool = False
        self.stats: dict[str, list[float]] = {}  # name -> [calls, total ms, max ms]

    def enable(self, on: bool = True) -> Self:
        if not on:
            return self.disable()
        self.enabled = True
        if self not in Perf._active:
            Perf._active.append(self)
        return self

    def disable(self) -> Self:
        self.enabled = False
        self.stats.clear()
        if self in Perf._active:
            Perf._active.remove(self)
        return self

    @contextmanager
    def measure(self, name: str, report: bool = False):
        """Time the block under `name`; `report` also prints it right away (startup steps)."""
        if not self.enabled:
            yield
            return
        Perf._start_timer()
        start = time.perf_counter()
        try:
            yield
        finally:
            ms = (time.perf_counter() - start) * 1000
            stat = self.stats.setdefault(name, [0, 0.0, 0.0])
            stat[0] += 1
            stat[1] += ms
            stat[2] = max(stat[2], ms)
            if report:
                self.note("%s %.1f ms" % (name, ms))
            elif ms >= SLOW_MS:
                print("%s [%s] slow %s %.1f ms" % (PREFIX, self.name, name, ms))

    def note(self, text: str):
        if self.enabled:
            print("%s [%s] %s" % (PREFIX, self.name, text))

    def report(self):
        if not self.stats:
            return
        items = sorted(self.stats.items(), key=lambda item: -item[1][1])
        print(
            "%s [%s] last %ds: %s"
            % (
                PREFIX,
                self.name,
                REPORT_MS // 1000,
                "; ".join(
                    "%s %dx %.1f ms (max %.1f)" % (name, calls, total, longest)
                    for name, (calls, total, longest) in items
                ),
            )
        )
        self.stats.clear()

    @classmethod
    def _start_timer(cls):
        if cls._timer is None:
            cls._timer = QTimer()
            cls._timer.timeout.connect(cls._report_all)
            cls._timer.start(REPORT_MS)

    @classmethod
    def _report_all(cls):
        for perf in cls._active:
            perf.report()

    @classmethod
    def stop_all(cls):
        """Stop the summary timer (it restarts on the next measurement)."""
        if cls._timer is not None:
            cls._timer.stop()
            cls._timer = None
