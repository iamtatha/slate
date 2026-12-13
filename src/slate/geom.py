"""Shared value types.

D5 seam 1: ``Mat4`` is *the* transform representation from the first commit. 2D work
only ever touches the top-left 2x3 block, but 2.5D perspective and the phase-6 3D
viewport both need the full 4x4, and widening it later would touch every node.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Vec2:
    x: float = 0.0
    y: float = 0.0

    def __add__(self, other: Vec2) -> Vec2:
        return Vec2(self.x + other.x, self.y + other.y)

    def __sub__(self, other: Vec2) -> Vec2:
        return Vec2(self.x - other.x, self.y - other.y)

    def __mul__(self, k: float) -> Vec2:
        return Vec2(self.x * k, self.y * k)


@dataclass(frozen=True, slots=True)
class Size:
    w: float = 0.0
    h: float = 0.0


@dataclass(frozen=True, slots=True)
class Rect:
    x: float = 0.0
    y: float = 0.0
    w: float = 0.0
    h: float = 0.0

    @property
    def center(self) -> Vec2:
        return Vec2(self.x + self.w / 2, self.y + self.h / 2)

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def bottom(self) -> float:
        return self.y + self.h

    def inset(self, dx: float, dy: float | None = None) -> Rect:
        dy = dx if dy is None else dy
        return Rect(self.x + dx, self.y + dy, self.w - 2 * dx, self.h - 2 * dy)


@dataclass(frozen=True, slots=True)
class Mat4:
    """Row-major 4x4 matrix. Immutable; every operation returns a new matrix."""

    m: tuple[float, ...] = (
        1.0, 0.0, 0.0, 0.0,
        0.0, 1.0, 0.0, 0.0,
        0.0, 0.0, 1.0, 0.0,
        0.0, 0.0, 0.0, 1.0,
    )

    def __post_init__(self) -> None:
        if len(self.m) != 16:
            raise ValueError(f"Mat4 needs 16 values, got {len(self.m)}")

    # -- constructors ---------------------------------------------------
    @staticmethod
    def identity() -> Mat4:
        return Mat4()

    @staticmethod
    def translate(x: float = 0.0, y: float = 0.0, z: float = 0.0) -> Mat4:
        return Mat4((
            1.0, 0.0, 0.0, x,
            0.0, 1.0, 0.0, y,
            0.0, 0.0, 1.0, z,
            0.0, 0.0, 0.0, 1.0,
        ))

    @staticmethod
    def scale(sx: float = 1.0, sy: float | None = None, sz: float = 1.0) -> Mat4:
        sy = sx if sy is None else sy
        return Mat4((
            sx, 0.0, 0.0, 0.0,
            0.0, sy, 0.0, 0.0,
            0.0, 0.0, sz, 0.0,
            0.0, 0.0, 0.0, 1.0,
        ))

    @staticmethod
    def rotate_z(radians: float) -> Mat4:
        c, s = math.cos(radians), math.sin(radians)
        return Mat4((
             c,  -s, 0.0, 0.0,
             s,   c, 0.0, 0.0,
            0.0, 0.0, 1.0, 0.0,
            0.0, 0.0, 0.0, 1.0,
        ))

    # -- algebra --------------------------------------------------------
    def __matmul__(self, other: Mat4) -> Mat4:
        a, b = self.m, other.m
        out = []
        for row in range(4):
            for col in range(4):
                out.append(sum(a[row * 4 + k] * b[k * 4 + col] for k in range(4)))
        return Mat4(tuple(out))

    def apply(self, p: Vec2, z: float = 0.0) -> Vec2:
        """Transform a point, dividing through by w for perspective."""
        m = self.m
        x = m[0] * p.x + m[1] * p.y + m[2] * z + m[3]
        y = m[4] * p.x + m[5] * p.y + m[6] * z + m[7]
        w = m[12] * p.x + m[13] * p.y + m[14] * z + m[15]
        if w not in (0.0, 1.0):
            return Vec2(x / w, y / w)
        return Vec2(x, y)

    @property
    def is_identity(self) -> bool:
        return self.m == Mat4().m

    def to_rows(self) -> list[list[float]]:
        return [list(self.m[i * 4:(i + 1) * 4]) for i in range(4)]

    @staticmethod
    def from_rows(rows: Iterable[Iterable[float]]) -> Mat4:
        return Mat4(tuple(float(v) for row in rows for v in row))


def compose(*mats: Mat4) -> Mat4:
    """Left-to-right composition: ``compose(a, b)`` applies ``b`` then ``a``."""
    out = Mat4.identity()
    for m in mats:
        out = out @ m
    return out
