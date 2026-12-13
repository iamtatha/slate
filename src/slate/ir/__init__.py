"""Scene IR — the contract every front end and every renderer talks to.

The IR is deliberately dumb: node types are opaque strings, properties are plain JSON
values, and nothing here knows how a node is laid out or drawn. That is what makes the
phase-7 YAML front end, ``slate gen``, cross-machine caching and alternative renderers
cheap rather than rewrites (PLAN.md D1).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from typing import Any

IR_VERSION = "0.1"

#: A snapshot of every node's properties at one point in the timeline.
Snapshot = dict[str, dict[str, Any]]


@dataclass(frozen=True, slots=True)
class Beat:
    """One committed state change: animate for ``duration``, then sit for ``hold``.

    D6: ``duration`` is how fast things change, ``hold`` is how long they then sit
    still. They are separate numbers and neither is derived from the other.
    """

    duration: float
    hold: float
    label: str | None = None
    #: Easing curve name; ``None`` means the default (phase 1: the theme's default).
    easing: str | None = None

    @property
    def total(self) -> float:
        return self.duration + self.hold


@dataclass(slots=True)
class SceneIR:
    name: str
    size: tuple[int, int] = (1920, 1080)
    fps: int = 30
    background: str = "bg"
    #: Creation order. Node identity is by key; order decides paint order.
    order: list[str] = field(default_factory=list)
    #: ``types[key]`` is a registered node-type name (see slate.registry).
    types: dict[str, str] = field(default_factory=dict)
    #: ``snapshots[i]`` is the state *after* ``beats[i - 1]``; index 0 is the opening state.
    snapshots: list[Snapshot] = field(default_factory=list)
    beats: list[Beat] = field(default_factory=list)
    version: str = IR_VERSION

    def __post_init__(self) -> None:
        if len(self.snapshots) != len(self.beats) + 1:
            raise ValueError(
                f"{self.name}: expected {len(self.beats) + 1} snapshots for "
                f"{len(self.beats)} beats, got {len(self.snapshots)}"
            )

    @property
    def duration(self) -> float:
        return sum(b.total for b in self.beats)

    @property
    def frame_count(self) -> int:
        return max(1, round(self.duration * self.fps))

    def with_size(self, size: tuple[int, int]) -> SceneIR:
        """Return a copy at a different frame size.

        Phase 5's responsive export leans on this: layout is re-solved from the same
        IR rather than the composition being re-authored per aspect ratio.
        """
        return replace(self, size=size)

    # -- serialisation --------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "name": self.name,
            "size": list(self.size),
            "fps": self.fps,
            "background": self.background,
            "order": list(self.order),
            "types": dict(self.types),
            "snapshots": self.snapshots,
            "beats": [
                {
                    "duration": b.duration,
                    "hold": b.hold,
                    "label": b.label,
                    "easing": b.easing,
                }
                for b in self.beats
            ],
        }

    @staticmethod
    def from_dict(data: dict[str, Any]) -> SceneIR:
        version = data.get("version", IR_VERSION)
        major = version.split(".")[0]
        if major != IR_VERSION.split(".")[0]:
            raise ValueError(
                f"IR major version {version} is not readable by slate "
                f"(expected {IR_VERSION})"
            )
        return SceneIR(
            name=data["name"],
            size=tuple(data.get("size", (1920, 1080))),  # type: ignore[arg-type]
            fps=data.get("fps", 30),
            background=data.get("background", "bg"),
            order=list(data.get("order", [])),
            types=dict(data.get("types", {})),
            snapshots=list(data.get("snapshots", [])),
            beats=[
                Beat(b["duration"], b["hold"], b.get("label"), b.get("easing"))
                for b in data.get("beats", [])
            ],
            version=version,
        )

    def to_json(self, *, indent: int | None = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, sort_keys=True)

    @staticmethod
    def from_json(text: str) -> SceneIR:
        return SceneIR.from_dict(json.loads(text))


__all__ = ["IR_VERSION", "Beat", "SceneIR", "Snapshot"]
