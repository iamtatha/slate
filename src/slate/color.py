"""Colour values and the placeholder semantic palette.

A real ``Theme`` (palette + type scale + spacing scale + easing defaults) lands in
phase 1. This module exists so that phase 0 output already resolves ``color="accent"``
through semantic names rather than scattering hex literals through scene code.
"""

from __future__ import annotations

from dataclasses import dataclass

ColorLike = "Color | str | tuple[float, ...]"


@dataclass(frozen=True, slots=True)
class Color:
    r: float = 0.0
    g: float = 0.0
    b: float = 0.0
    a: float = 1.0

    @staticmethod
    def from_hex(text: str) -> Color:
        h = text.lstrip("#")
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        if len(h) not in (6, 8):
            raise ValueError(f"bad hex colour {text!r}")
        vals = [int(h[i:i + 2], 16) / 255.0 for i in range(0, len(h), 2)]
        if len(vals) == 3:
            vals.append(1.0)
        return Color(*vals)

    def with_alpha(self, a: float) -> Color:
        return Color(self.r, self.g, self.b, a)

    def as_tuple(self) -> tuple[float, float, float, float]:
        return (self.r, self.g, self.b, self.a)


# Placeholder palette. Phase 1 replaces this with a Theme object carrying a light
# variant and contrast checks; the *names* are the stable part.
PALETTE: dict[str, Color] = {
    "bg": Color.from_hex("#0F1117"),
    "surface": Color.from_hex("#171A22"),
    "fg": Color.from_hex("#E8EAED"),
    "muted": Color.from_hex("#8A93A6"),
    "accent": Color.from_hex("#4C9AFF"),
    "ok": Color.from_hex("#3DD68C"),
    "warn": Color.from_hex("#FFB224"),
    "danger": Color.from_hex("#FF6B6B"),
}


def resolve(value: object, default: Color | None = None) -> Color:
    """Resolve a semantic name, hex string, tuple or Color into a Color."""
    if value is None:
        return default if default is not None else PALETTE["fg"]
    if isinstance(value, Color):
        return value
    if isinstance(value, str):
        if value in PALETTE:
            return PALETTE[value]
        if value.startswith("#"):
            return Color.from_hex(value)
        raise ValueError(
            f"unknown colour {value!r}; use a hex string or one of {sorted(PALETTE)}"
        )
    if isinstance(value, (tuple, list)):
        vals = [float(v) for v in value]
        if len(vals) == 3:
            vals.append(1.0)
        if len(vals) != 4:
            raise ValueError(f"colour tuple needs 3 or 4 values, got {len(vals)}")
        return Color(*vals)
    raise TypeError(f"cannot resolve colour from {type(value).__name__}")
