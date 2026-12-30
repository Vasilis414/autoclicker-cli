"""Click planning and the click loop. Standard library only."""

from __future__ import annotations

import math
import re
import time
from dataclasses import dataclass
from typing import Callable, Optional, Protocol, Tuple

Point = Tuple[int, int]

MIN_INTERVAL = 0.01
BUTTONS = ("left", "right", "middle")

# Waits are cut into slices this long so the failsafe reacts promptly.
POLL_SECONDS = 0.05
CORNER_PIXELS = 2
DRIFT_PIXELS = 25
# Absorbs float rounding when comparing times.
EPSILON = 1e-9

_DURATION = re.compile(r"(\d+(?:\.\d+)?|\.\d+)\s*(ms|s|m)", re.IGNORECASE)
_UNIT_SECONDS = {"ms": 0.001, "s": 1.0, "m": 60.0}


class ClickBackend(Protocol):
    """What the click loop needs from a mouse."""

    def position(self) -> Point: ...

    def move(self, point: Point) -> None: ...

    def click(self, button: str) -> None: ...


def parse_duration(text: str) -> float:
    """Convert ``250ms``, ``1.5s`` or ``2m`` to seconds."""
    match = _DURATION.fullmatch(text.strip())
    if match is None:
        raise ValueError(f"invalid time {text!r}: use a number with a unit, e.g. 250ms, 1.5s or 2m")
    return float(match.group(1)) * _UNIT_SECONDS[match.group(2).lower()]


def parse_position(text: str) -> Point:
    """Convert ``X,Y`` to a pair of integers."""
    match = re.fullmatch(r"\s*(-?\d+)\s*,\s*(-?\d+)\s*", text)
    if match is None:
        raise ValueError(f"invalid position {text!r}: use X,Y in pixels, e.g. 640,480")
    return int(match.group(1)), int(match.group(2))


@dataclass(frozen=True)
class ClickPlan:
    """A validated description of one run; it ends by count or by duration."""

    interval: float
    count: Optional[int] = None
    duration: Optional[float] = None
    button: str = "left"
    position: Optional[Point] = None
    start_delay: float = 0.0
    failsafe: bool = True

    def __post_init__(self) -> None:
        if not math.isfinite(self.interval) or self.interval < MIN_INTERVAL:
            raise ValueError(f"interval must be at least {MIN_INTERVAL * 1000:g}ms")
        if (self.count is None) == (self.duration is None):
            raise ValueError("give either a count or a duration")
        if self.count is not None and self.count < 1:
            raise ValueError("count must be at least 1")
        if self.duration is not None and not (math.isfinite(self.duration) and self.duration > 0):
            raise ValueError("duration must be greater than zero")
        if self.button not in BUTTONS:
            raise ValueError(f"button must be one of: {', '.join(BUTTONS)}")
        if not math.isfinite(self.start_delay) or self.start_delay < 0:
            raise ValueError("start delay cannot be negative")

    @property
    def expected_clicks(self) -> int:
        """How many clicks the run makes if nothing stops or slows it."""
        if self.count is not None:
            return self.count
        assert self.duration is not None
        return max(1, math.ceil(self.duration / self.interval - EPSILON))

    def includes(self, index: int, offset: float) -> bool:
        """Whether click number ``index``, due ``offset`` seconds in, belongs to the run."""
        if self.count is not None:
            return index < self.count
        assert self.duration is not None
        return offset < self.duration - EPSILON


@dataclass(frozen=True)
class RunResult:
    clicks: int
    stopped_by: str  # "finished", "failsafe" or "interrupt"


class _FailsafeTriggered(Exception):
    pass


class Clicker:
    """Carry out a ClickPlan on a backend."""

    def __init__(
        self,
        backend: ClickBackend,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._backend = backend
        self._clock = clock
        self._sleep = sleep

    def run(self, plan: ClickPlan) -> RunResult:
        clicks = 0
        try:
            self._wait_until(self._clock() + plan.start_delay, plan, placed=False)
            if plan.position is not None:
                self._backend.move(plan.position)
            start = self._clock()
            offset = 0.0
            while plan.includes(clicks, offset):
                self._wait_until(start + offset, plan, placed=True)
                if plan.position is not None:
                    self._backend.move(plan.position)
                self._backend.click(plan.button)
                clicks += 1
                # Schedule from the start time so that small delays do not add
                # up. After a long stall, carry on from now without a burst.
                offset = max(offset + plan.interval, self._clock() - start)
        except _FailsafeTriggered:
            return RunResult(clicks, "failsafe")
        except KeyboardInterrupt:
            return RunResult(clicks, "interrupt")
        return RunResult(clicks, "finished")

    def _wait_until(self, deadline: float, plan: ClickPlan, placed: bool) -> None:
        while True:
            if plan.failsafe:
                self._check_failsafe(plan.position if placed else None)
            remaining = deadline - self._clock()
            if remaining <= EPSILON:
                return
            self._sleep(min(remaining, POLL_SECONDS))

    def _check_failsafe(self, target: Optional[Point]) -> None:
        x, y = self._backend.position()
        if target is None:
            triggered = 0 <= x <= CORNER_PIXELS and 0 <= y <= CORNER_PIXELS
        else:
            triggered = max(abs(x - target[0]), abs(y - target[1])) > DRIFT_PIXELS
        if triggered:
            raise _FailsafeTriggered
