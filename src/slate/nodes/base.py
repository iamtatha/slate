"""The public node contract (D7).

Built-in node types implement exactly this interface — there are no privileged
internals. Dogfooding it is the only reliable way to keep the plugin contract honest,
and the phase-6 3D viewport is just another node implementing these four methods.

Node types are *stateless handlers*: all state lives in the IR snapshots and is passed
in as a plain ``props`` dict. That is what keeps the IR serialisable (D1).
"""

from __future__ import annotations

from typing import Any, ClassVar

from ..color import Color
from ..color import resolve as resolve_color
from ..geom import Mat4, Rect, Size, Vec2, compose
from ..render.backend import Backend, RenderContext


class NodeType:
    """Base class for every node type."""

    #: Registered type name; set by the ``@node_type`` decorator.
    type_name: ClassVar[str] = ""

    #: Property defaults, merged under every snapshot's props.
    defaults: ClassVar[dict[str, Any]] = {
        "x": 0.0,
        "y": 0.0,
        "opacity": 1.0,
        "rotation": 0.0,
        "scale": 1.0,
    }

    #: Properties holding colours. They live in the IR as names or hex strings, which
    #: would otherwise *step* at the midpoint; declaring them here lets the planner
    #: cross-fade instead. This is the minimal form of the per-property transition
    #: kinds that phase 1 generalises (text morphing, path draw-on).
    color_props: ClassVar[frozenset[str]] = frozenset()

    # -- contract -------------------------------------------------------
    def measure(self, props: dict[str, Any], ctx: RenderContext) -> Size:
        """Intrinsic size, ignoring position. Layout pass 1."""
        raise NotImplementedError

    def arrange(self, props: dict[str, Any], ctx: RenderContext) -> Rect:
        """Final box in scene space. Layout pass 2.

        Phase 0 is absolute positioning: ``x``/``y`` are the node's centre. The phase-1
        layout solver calls this with a box assigned by the parent container instead.
        """
        size = self.measure(props, ctx)
        p = self.resolve(props)
        return Rect(p["x"] - size.w / 2, p["y"] - size.h / 2, size.w, size.h)

    def draw(
        self, props: dict[str, Any], backend: Backend, ctx: RenderContext
    ) -> None:
        """Emit backend calls. The pipeline has already applied the node transform."""
        raise NotImplementedError

    def diff(self, a: dict[str, Any], b: dict[str, Any]) -> list[str]:
        """Property names that differ between two states.

        The phase-0 planner interpolates generically, so the default is sufficient.
        Nodes override when a property needs a bespoke transition (text morphing,
        path draw-on) — which is phase 1.
        """
        a, b = self.resolve(a), self.resolve(b)
        return sorted({k for k in {*a, *b} if a.get(k) != b.get(k)})

    def transition_kinds(self) -> dict[str, str]:
        """Per-property transition kinds, for the planner.

        ``"color"`` means resolve both sides through the palette and blend; anything
        unlisted uses the default type-based interpolation.
        """
        return dict.fromkeys(self.color_props, "color")

    # -- helpers --------------------------------------------------------
    def resolve(self, props: dict[str, Any]) -> dict[str, Any]:
        return {**self.defaults, **props}

    def transform(self, props: dict[str, Any], ctx: RenderContext) -> Mat4:
        """Rotation and scale about the node's own centre."""
        p = self.resolve(props)
        rotation = float(p.get("rotation") or 0.0)
        scale = float(p.get("scale") or 1.0)
        if rotation == 0.0 and scale == 1.0:
            return Mat4.identity()
        centre = self.arrange(props, ctx).center
        return compose(
            Mat4.translate(centre.x, centre.y),
            Mat4.rotate_z(rotation),
            Mat4.scale(scale),
            Mat4.translate(-centre.x, -centre.y),
        )

    def alpha(self, props: dict[str, Any], ctx: RenderContext) -> float:
        return max(0.0, min(1.0, float(self.resolve(props).get("opacity", 1.0)) * ctx.alpha))

    def colour(
        self,
        props: dict[str, Any],
        name: str,
        ctx: RenderContext,
        default: Color | str | None = None,
    ) -> Color | None:
        """Resolve a colour property and fold in the node's effective opacity."""
        p = self.resolve(props)
        raw = p.get(name, default)
        if raw is None:
            return None
        colour = resolve_color(raw)
        alpha = self.alpha(props, ctx)
        return colour.with_alpha(colour.a * alpha) if alpha < 1.0 else colour

    @staticmethod
    def position(props: dict[str, Any]) -> Vec2:
        return Vec2(float(props.get("x", 0.0)), float(props.get("y", 0.0)))
