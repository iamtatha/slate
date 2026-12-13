"""Type-keyed interpolator registry (D5 seam 4).

Interpolation dispatches on the *type* of the value being animated, through a registry.
Adding quaternion/rotation interpolation at phase 6 is therefore a registration call,
not an edit to a ``match`` statement buried in the diff planner.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ..color import Color

Interpolator = Callable[[Any, Any, float], Any]

_INTERPOLATORS: dict[type, Interpolator] = {}


def register_interpolator(kind: type, fn: Interpolator) -> None:
    _INTERPOLATORS[kind] = fn


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _lerp_number(a: Any, b: Any, t: float) -> float:
    return lerp(float(a), float(b), t)


def _clamp01(v: float) -> float:
    return 0.0 if v < 0.0 else 1.0 if v > 1.0 else v


def _lerp_color(a: Color, b: Color, t: float) -> Color:
    # Overshooting easings can push t outside [0, 1]; channels must not follow it
    # out of gamut.
    return Color(
        _clamp01(lerp(a.r, b.r, t)),
        _clamp01(lerp(a.g, b.g, t)),
        _clamp01(lerp(a.b, b.b, t)),
        _clamp01(lerp(a.a, b.a, t)),
    )


def _lerp_sequence(a: Any, b: Any, t: float) -> Any:
    if len(a) != len(b):
        return b if t >= 0.5 else a
    return type(a)(interpolate(x, y, t) for x, y in zip(a, b, strict=True))


def _step(a: Any, b: Any, t: float) -> Any:
    """Fallback: switch at the midpoint.

    Used for strings and anything else with no meaningful in-between. Text *morphing*
    is a phase-1 concern and will register a real interpolator for ``str``.
    """
    return b if t >= 0.5 else a


register_interpolator(int, _lerp_number)
register_interpolator(float, _lerp_number)
register_interpolator(bool, _step)
register_interpolator(str, _step)
register_interpolator(Color, _lerp_color)
register_interpolator(tuple, _lerp_sequence)
register_interpolator(list, _lerp_sequence)


def interpolate(a: Any, b: Any, t: float) -> Any:
    """Interpolate between two property values.

    ``t`` may fall outside [0, 1]: overshooting easings such as ``out-back`` are
    *supposed* to pass the target and settle back, so only the exact endpoints
    short-circuit. Clamping here instead would silently flatten every overshoot.

    Mismatched types step rather than raising: a scene that swaps a node's property
    from a number to a string is odd, but it should not crash a render.
    """
    if t == 0.0:
        return a
    if t == 1.0:
        return b
    if a is None or b is None:
        return _step(a, b, t)
    if type(a) is not type(b):
        return _step(a, b, t)
    fn = _INTERPOLATORS.get(type(a))
    if fn is None:
        for kind, candidate in _INTERPOLATORS.items():
            if isinstance(a, kind):
                fn = candidate
                break
    return (fn or _step)(a, b, t)
