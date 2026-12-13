"""Skia implementation of :class:`~slate.render.backend.Backend`."""

from __future__ import annotations

from typing import Any

import numpy as np
import skia

from ..color import Color
from ..geom import Mat4, Rect, Size, Vec2


def _color4f(c: Color) -> Any:
    return skia.Color4f(c.r, c.g, c.b, c.a)


def _rect(r: Rect) -> Any:
    return skia.Rect.MakeXYWH(r.x, r.y, r.w, r.h)


def _m44(m: Mat4) -> Any:
    rows = m.to_rows()
    out = skia.M44()
    for row in range(4):
        for col in range(4):
            out.setRC(row, col, rows[row][col])
    return out


class SkiaBackend:
    """CPU raster surface. GPU surfaces plug in here without changing the protocol."""

    def __init__(self, width: int, height: int, *, font_family: str | None = None):
        self.width = width
        self.height = height
        self._surface = skia.Surface(width, height)
        self._canvas: Any | None = None
        self._font_mgr = skia.FontMgr()
        self._default_family = font_family or _pick_default_family(self._font_mgr)
        self._typefaces: dict[tuple[str | None, int], Any] = {}
        self._fonts: dict[tuple[str | None, int, float], Any] = {}

    # -- surface --------------------------------------------------------
    def begin_frame(self) -> None:
        self._canvas = self._surface.getCanvas()

    def end_frame(self) -> None:
        self._surface.flushAndSubmit()
        self._canvas = None

    @property
    def canvas(self) -> Any:
        if self._canvas is None:
            raise RuntimeError("draw calls must happen between begin_frame/end_frame")
        return self._canvas

    def clear(self, color: Color) -> None:
        self.canvas.clear(_color4f(color))

    def snapshot(self) -> np.ndarray:
        arr = self._surface.toarray(colorType=skia.kRGBA_8888_ColorType)
        return np.ascontiguousarray(arr)

    # -- state ----------------------------------------------------------
    def save(self) -> None:
        self.canvas.save()

    def restore(self) -> None:
        self.canvas.restore()

    def transform(self, matrix: Mat4) -> None:
        if not matrix.is_identity:
            self.canvas.concat(_m44(matrix))

    def clip_rect(self, rect: Rect) -> None:
        self.canvas.clipRect(_rect(rect))

    # -- paints ---------------------------------------------------------
    def _fill_paint(self, color: Color) -> Any:
        return skia.Paint(Color=_color4f(color), AntiAlias=True)

    def _stroke_paint(self, color: Color, width: float) -> Any:
        return skia.Paint(
            Color=_color4f(color),
            AntiAlias=True,
            Style=skia.Paint.kStroke_Style,
            StrokeWidth=width,
        )

    # -- drawing --------------------------------------------------------
    def draw_rect(
        self,
        rect: Rect,
        fill: Color | None = None,
        stroke: Color | None = None,
        stroke_width: float = 0.0,
        radius: float = 0.0,
    ) -> None:
        r = _rect(rect)
        if fill is not None and fill.a > 0:
            if radius > 0:
                self.canvas.drawRoundRect(r, radius, radius, self._fill_paint(fill))
            else:
                self.canvas.drawRect(r, self._fill_paint(fill))
        if stroke is not None and stroke_width > 0 and stroke.a > 0:
            paint = self._stroke_paint(stroke, stroke_width)
            if radius > 0:
                self.canvas.drawRoundRect(r, radius, radius, paint)
            else:
                self.canvas.drawRect(r, paint)

    def draw_circle(
        self,
        center: Vec2,
        radius: float,
        fill: Color | None = None,
        stroke: Color | None = None,
        stroke_width: float = 0.0,
    ) -> None:
        if fill is not None and fill.a > 0:
            self.canvas.drawCircle(center.x, center.y, radius, self._fill_paint(fill))
        if stroke is not None and stroke_width > 0 and stroke.a > 0:
            self.canvas.drawCircle(
                center.x, center.y, radius, self._stroke_paint(stroke, stroke_width)
            )

    def draw_line(self, a: Vec2, b: Vec2, color: Color, width: float = 1.0) -> None:
        self.canvas.drawLine(a.x, a.y, b.x, b.y, self._stroke_paint(color, width))

    # -- text -----------------------------------------------------------
    def _typeface(self, family: str | None, weight: int) -> Any:
        key = (family, weight)
        if key not in self._typefaces:
            name = family or self._default_family
            style = skia.FontStyle(
                weight, skia.FontStyle.kNormal_Width, skia.FontStyle.kUpright_Slant
            )
            tf = self._font_mgr.matchFamilyStyle(name, style)
            if tf is None:
                tf = self._font_mgr.matchFamilyStyle(self._default_family, style)
            self._typefaces[key] = tf
        return self._typefaces[key]

    def _font(self, family: str | None, weight: int, size: float) -> Any:
        key = (family, weight, size)
        if key not in self._fonts:
            font = skia.Font(self._typeface(family, weight), size)
            font.setSubpixel(True)
            font.setEdging(skia.Font.Edging.kAntiAlias)
            self._fonts[key] = font
        return self._fonts[key]

    def draw_text(
        self,
        text: str,
        origin: Vec2,
        size: float,
        color: Color,
        family: str | None = None,
        weight: int = 400,
    ) -> None:
        if not text:
            return
        font = self._font(family, weight, size)
        self.canvas.drawString(text, origin.x, origin.y, font, self._fill_paint(color))

    def measure_text(
        self, text: str, size: float, family: str | None = None, weight: int = 400
    ) -> Size:
        font = self._font(family, weight, size)
        width = font.measureText(text)
        metrics = font.getMetrics()
        return Size(w=float(width), h=float(metrics.fDescent - metrics.fAscent))

    def text_baseline_offset(
        self, size: float, family: str | None = None, weight: int = 400
    ) -> float:
        """Distance from a text box's top edge down to the baseline."""
        metrics = self._font(family, weight, size).getMetrics()
        return float(-metrics.fAscent)

    # -- images ---------------------------------------------------------
    def draw_image(
        self, image: Any, dst: Rect, matrix: Mat4 | None = None, alpha: float = 1.0
    ) -> None:
        if image is None:
            return
        self.canvas.save()
        try:
            if matrix is not None and not matrix.is_identity:
                self.canvas.concat(_m44(matrix))
            paint = skia.Paint(AntiAlias=True)
            if alpha < 1.0:
                paint.setAlphaf(alpha)
            self.canvas.drawImageRect(image, _rect(dst), skia.SamplingOptions(), paint)
        finally:
            self.canvas.restore()


def _pick_default_family(font_mgr: Any) -> str:
    """Pick a sane UI font that actually exists on this machine.

    Phase 1 replaces this with bundled fonts, so that output is identical across
    machines — a precondition for the snapshot tests in FEATURES.md §8.
    """
    preferred = (
        "Inter",
        "Helvetica Neue",
        "Helvetica",
        "Arial",
        "DejaVu Sans",
        "Liberation Sans",
        "Segoe UI",
    )
    available = {font_mgr.getFamilyName(i) for i in range(font_mgr.countFamilies())}
    for name in preferred:
        if name in available:
            return name
    return next(iter(sorted(available)), "sans-serif")
