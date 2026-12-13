"""Easing, interpolation and the state-diff planner."""

from __future__ import annotations

from .easing import DEFAULT_EASING, EASINGS
from .interpolate import interpolate, register_interpolator
from .plan import Segment, Timeline, plan

__all__ = [
    "DEFAULT_EASING",
    "EASINGS",
    "Segment",
    "Timeline",
    "interpolate",
    "plan",
    "register_interpolator",
]
