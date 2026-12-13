"""State-diff planning: snapshots + beats -> a sampleable timeline.

This is the phase-0 core of PLAN.md §3. The author mutates node state; each ``beat()``
commits a snapshot. Here we diff consecutive snapshots and work out the motion, rather
than the author naming a transition.

Phase 1 extends this with per-property transition kinds (text morphing, draw-on for
paths) and key-based identity warnings. The shape of the pass does not change.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..color import resolve as resolve_color
from ..ir import SceneIR, Snapshot
from . import easing as easing_mod
from .interpolate import interpolate

#: Property carrying a node's opacity; fades in/out are applied through it.
OPACITY = "opacity"

#: node key -> property name -> transition kind, collected from the node types.
Kinds = dict[str, dict[str, str]]


@dataclass(frozen=True, slots=True)
class Segment:
    start: float
    duration: float
    hold: float
    frm: Snapshot
    to: Snapshot
    easing: str | None = None

    @property
    def end(self) -> float:
        return self.start + self.duration + self.hold


class Timeline:
    """Resolves scene state at any point in time."""

    def __init__(
        self,
        segments: list[Segment],
        opening: Snapshot,
        duration: float,
        kinds: Kinds | None = None,
    ):
        self._segments = segments
        self._opening = opening
        self._kinds: Kinds = kinds or {}
        self.duration = duration

    @property
    def segments(self) -> list[Segment]:
        return list(self._segments)

    def sample(self, t: float) -> Snapshot:
        if not self._segments:
            return _clone(self._opening)
        if t <= 0.0:
            return _clone(self._segments[0].frm)

        seg = self._segments[-1]
        for candidate in self._segments:
            if t < candidate.end:
                seg = candidate
                break

        local = t - seg.start
        if seg.duration <= 0.0:
            progress = 1.0
        else:
            progress = min(1.0, max(0.0, local / seg.duration))
        eased = easing_mod.get(seg.easing)(progress)
        return _blend(seg.frm, seg.to, eased, self._kinds)


def plan(ir: SceneIR) -> Timeline:
    segments: list[Segment] = []
    clock = 0.0
    for i, beat in enumerate(ir.beats):
        segments.append(
            Segment(
                start=clock,
                duration=beat.duration,
                hold=beat.hold,
                frm=ir.snapshots[i],
                to=ir.snapshots[i + 1],
                easing=beat.easing,
            )
        )
        clock += beat.total
    opening = ir.snapshots[0] if ir.snapshots else {}
    return Timeline(segments, opening, clock, _collect_kinds(ir))


def _collect_kinds(ir: SceneIR) -> Kinds:
    """Ask each node type how its properties should transition (D7)."""
    from ..nodes import handler

    kinds: Kinds = {}
    for key, type_name in ir.types.items():
        try:
            declared = handler(type_name).transition_kinds()
        except (KeyError, TypeError):  # unknown/invalid type: fall back to defaults
            continue
        if declared:
            kinds[key] = declared
    return kinds


def _clone(snapshot: Snapshot) -> Snapshot:
    return {key: dict(props) for key, props in snapshot.items()}


def _blend(frm: Snapshot, to: Snapshot, t: float, kinds: Kinds | None = None) -> Snapshot:
    """Diff two snapshots and produce the in-between state.

    Nodes present on only one side fade: appearing nodes ramp opacity up from zero,
    departing nodes ramp down. Everything else interpolates per property.
    """
    kinds = kinds or {}
    out: Snapshot = {}
    for key in {*frm, *to}:
        a, b = frm.get(key), to.get(key)
        if a is not None and b is not None:
            out[key] = _blend_props(a, b, t, kinds.get(key, {}))
        elif b is not None:  # appearing
            props = dict(b)
            props[OPACITY] = float(props.get(OPACITY, 1.0)) * t
            out[key] = props
        elif a is not None:  # departing
            props = dict(a)
            props[OPACITY] = float(props.get(OPACITY, 1.0)) * (1.0 - t)
            out[key] = props
    return out


def _blend_props(
    a: dict[str, Any],
    b: dict[str, Any],
    t: float,
    kinds: dict[str, str] | None = None,
) -> dict[str, Any]:
    kinds = kinds or {}
    out: dict[str, Any] = {}
    for name in {*a, *b}:
        if name in a and name in b:
            av, bv = a[name], b[name]
            if av == bv:
                out[name] = av
            elif kinds.get(name) == "color":
                out[name] = _blend_color(av, bv, t)
            else:
                out[name] = interpolate(av, bv, t)
        else:
            # Property set on only one side: no sensible origin, so take what exists.
            out[name] = a.get(name, b.get(name))
    return out


def _blend_color(a: Any, b: Any, t: float) -> Any:
    """Cross-fade two colours given as palette names, hex strings or Colors.

    Returns a ``Color``, which every colour-consuming node resolves unchanged. A
    transition to or from ``None`` (no fill) fades the alpha instead of popping.
    """
    try:
        ca = resolve_color(a) if a is not None else None
        cb = resolve_color(b) if b is not None else None
    except (ValueError, TypeError):
        return interpolate(a, b, t)

    if ca is None and cb is None:
        return None
    if ca is None:
        ca = cb.with_alpha(0.0)  # type: ignore[union-attr]
    if cb is None:
        cb = ca.with_alpha(0.0)
    return interpolate(ca, cb, t)
