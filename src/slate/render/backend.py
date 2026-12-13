"""The ``Backend`` protocol — the only thing that knows about pixels.

Kept deliberately narrow (a dozen primitives) so that a Cairo or browser backend can
slot in later without touching the DSL, the IR or any node type (PLAN.md D2).

Two constraints come from D5 and are load-bearing even though phase 0 has no 3D:

* ``draw_image`` takes a ``Mat4``. The phase-6 3D viewport composites through exactly
  this call, and ``s.image(...)`` needs it regardless (seam 2).
* Nothing in this protocol assumes a CPU-side buffer. ``snapshot()`` is the only way out
  to pixels, so a GPU-backed surface stays possible (seam 8).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

from ..color import Color
from ..geom import Mat4, Rect, Size, Vec2


@dataclass(slots=True)
class RenderContext:
    """What a node needs to know while measuring or drawing itself."""

    frame: Size
    backend: Backend | None = None
    #: Inherited opacity multiplier, so groups can fade their children.
    alpha: float = 1.0
    meta: dict[str, Any] = field(default_factory=dict)

    def measure_text(
        self, text: str, size: float, family: str | None = None, weight: int = 400
    ) -> Size:
        if self.backend is None:
            # Rough fallback so measurement works headless (tests, IR tooling).
            return Size(w=len(text) * size * 0.52, h=size * 1.2)
        return self.backend.measure_text(text, size, family, weight)


@runtime_checkable
class Backend(Protocol):
    """Rasterisation primitives. Implementations live in ``slate.render.*``."""

    # -- surface --------------------------------------------------------
    def begin_frame(self) -> None: ...
    def end_frame(self) -> None: ...
    def clear(self, color: Color) -> None: ...
    def snapshot(self) -> Any:
        """Return the finished frame as an RGBA array."""
        ...

    # -- state ----------------------------------------------------------
    def save(self) -> None: ...
    def restore(self) -> None: ...
    def transform(self, matrix: Mat4) -> None: ...
    def clip_rect(self, rect: Rect) -> None: ...

    # -- drawing --------------------------------------------------------
    def draw_rect(
        self,
        rect: Rect,
        fill: Color | None = None,
        stroke: Color | None = None,
        stroke_width: float = 0.0,
        radius: float = 0.0,
    ) -> None: ...

    def draw_circle(
        self,
        center: Vec2,
        radius: float,
        fill: Color | None = None,
        stroke: Color | None = None,
        stroke_width: float = 0.0,
    ) -> None: ...

    def draw_line(
        self, a: Vec2, b: Vec2, color: Color, width: float = 1.0
    ) -> None: ...

    def draw_text(
        self,
        text: str,
        origin: Vec2,
        size: float,
        color: Color,
        family: str | None = None,
        weight: int = 400,
    ) -> None: ...

    def measure_text(
        self, text: str, size: float, family: str | None = None, weight: int = 400
    ) -> Size: ...

    def draw_image(
        self, image: Any, dst: Rect, matrix: Mat4 | None = None, alpha: float = 1.0
    ) -> None:
        """Composite an existing surface/texture.

        D5 seam 2: the 3D viewport node renders into a texture and lands on screen
        through this call. Do not narrow ``image`` to a CPU buffer type.
        """
        ...
