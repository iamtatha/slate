"""Easing curves, looked up by name so they survive IR serialisation."""

from __future__ import annotations

import math
from collections.abc import Callable

Easing = Callable[[float], float]


def linear(t: float) -> float:
    return t


def smoothstep(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)


def ease_in(t: float) -> float:
    return t * t


def ease_out(t: float) -> float:
    return 1.0 - (1.0 - t) ** 2


def ease_in_out(t: float) -> float:
    return 2 * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 2 / 2


def ease_out_back(t: float) -> float:
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def ease_out_elastic(t: float) -> float:
    if t in (0.0, 1.0):
        return t
    c4 = (2 * math.pi) / 3
    return 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * c4) + 1


EASINGS: dict[str, Easing] = {
    "linear": linear,
    "smoothstep": smoothstep,
    "in": ease_in,
    "out": ease_out,
    "in-out": ease_in_out,
    "out-back": ease_out_back,
    "out-elastic": ease_out_elastic,
}

#: Phase 1 moves this onto the Theme object; the name stays the stable reference.
DEFAULT_EASING = "in-out"


def get(name: str | None) -> Easing:
    if name is None:
        name = DEFAULT_EASING
    try:
        return EASINGS[name]
    except KeyError:
        raise KeyError(f"unknown easing {name!r}; available: {sorted(EASINGS)}") from None
