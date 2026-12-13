"""Built-in node types for phase 0: text, rect, circle, line.

Deliberately few. PLAN.md caps the core at ~15 verbs; everything richer (code blocks,
charts, diagrams, the 3D viewport) arrives as a *widget* implementing the same
NodeType contract, which is exactly what a small core is for (FEATURES.md §10).
"""

from __future__ import annotations

from typing import Any

from ..geom import Rect, Size, Vec2
from ..registry import node_type
from ..render.backend import Backend, RenderContext
from .base import NodeType


@node_type("text")
class TextNode(NodeType):
    defaults = {
        **NodeType.defaults,
        "text": "",
        "size": 48.0,
        "color": "fg",
        "family": None,
        "weight": 400,
    }
    color_props = frozenset({"color"})

    def measure(self, props: dict[str, Any], ctx: RenderContext) -> Size:
        p = self.resolve(props)
        return ctx.measure_text(
            str(p["text"]), float(p["size"]), p["family"], int(p["weight"])
        )

    def draw(self, props: dict[str, Any], backend: Backend, ctx: RenderContext) -> None:
        p = self.resolve(props)
        colour = self.colour(props, "color", ctx)
        if colour is None or colour.a <= 0:
            return
        box = self.arrange(props, ctx)
        size = float(p["size"])
        offset = getattr(backend, "text_baseline_offset", None)
        baseline = box.y + (offset(size, p["family"], int(p["weight"])) if offset else size)
        backend.draw_text(
            str(p["text"]),
            Vec2(box.x, baseline),
            size,
            colour,
            p["family"],
            int(p["weight"]),
        )


@node_type("rect")
class RectNode(NodeType):
    defaults = {
        **NodeType.defaults,
        "w": 100.0,
        "h": 100.0,
        "fill": None,
        "stroke": None,
        "stroke_width": 0.0,
        "radius": 0.0,
    }
    color_props = frozenset({"fill", "stroke"})

    def measure(self, props: dict[str, Any], ctx: RenderContext) -> Size:
        p = self.resolve(props)
        return Size(float(p["w"]), float(p["h"]))

    def draw(self, props: dict[str, Any], backend: Backend, ctx: RenderContext) -> None:
        p = self.resolve(props)
        backend.draw_rect(
            self.arrange(props, ctx),
            fill=self.colour(props, "fill", ctx),
            stroke=self.colour(props, "stroke", ctx),
            stroke_width=float(p["stroke_width"]),
            radius=float(p["radius"]),
        )


@node_type("circle")
class CircleNode(NodeType):
    defaults = {
        **NodeType.defaults,
        "r": 50.0,
        "fill": "accent",
        "stroke": None,
        "stroke_width": 0.0,
    }
    color_props = frozenset({"fill", "stroke"})

    def measure(self, props: dict[str, Any], ctx: RenderContext) -> Size:
        r = float(self.resolve(props)["r"])
        return Size(r * 2, r * 2)

    def draw(self, props: dict[str, Any], backend: Backend, ctx: RenderContext) -> None:
        p = self.resolve(props)
        backend.draw_circle(
            self.arrange(props, ctx).center,
            float(p["r"]),
            fill=self.colour(props, "fill", ctx),
            stroke=self.colour(props, "stroke", ctx),
            stroke_width=float(p["stroke_width"]),
        )


@node_type("line")
class LineNode(NodeType):
    defaults = {
        **NodeType.defaults,
        "x2": 100.0,
        "y2": 0.0,
        "color": "muted",
        "width": 2.0,
    }
    color_props = frozenset({"color"})

    def measure(self, props: dict[str, Any], ctx: RenderContext) -> Size:
        p = self.resolve(props)
        return Size(abs(float(p["x2"]) - float(p["x"])), abs(float(p["y2"]) - float(p["y"])))

    def arrange(self, props: dict[str, Any], ctx: RenderContext) -> Rect:
        p = self.resolve(props)
        x1, y1, x2, y2 = (float(p["x"]), float(p["y"]), float(p["x2"]), float(p["y2"]))
        return Rect(min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1))

    def draw(self, props: dict[str, Any], backend: Backend, ctx: RenderContext) -> None:
        p = self.resolve(props)
        colour = self.colour(props, "color", ctx)
        if colour is None or colour.a <= 0:
            return
        backend.draw_line(
            Vec2(float(p["x"]), float(p["y"])),
            Vec2(float(p["x2"]), float(p["y2"])),
            colour,
            float(p["width"]),
        )
