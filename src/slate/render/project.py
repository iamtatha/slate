"""The Project stage (D5 seam 5).

One place owns scene-space -> screen-space conversion. In phase 0 that is almost
nothing: a pan/zoom/rotate camera expressed as a 4x4. It exists now anyway because
PLAN.md §4 is explicit that without it, pixel math scatters through the draw code and
the phase-6 3D camera has nowhere to live.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..geom import Mat4, Size, Vec2, compose


@dataclass(frozen=True, slots=True)
class Camera:
    """A 2.5D camera: pan, zoom, roll. Perspective arrives with the 3D viewport."""

    center: Vec2 | None = None
    zoom: float = 1.0
    rotation: float = 0.0

    def matrix(self, frame: Size) -> Mat4:
        focus = self.center or Vec2(frame.w / 2, frame.h / 2)
        return compose(
            Mat4.translate(frame.w / 2, frame.h / 2),
            Mat4.scale(self.zoom),
            Mat4.rotate_z(self.rotation),
            Mat4.translate(-focus.x, -focus.y),
        )

    def project(self, point: Vec2, frame: Size) -> Vec2:
        """Scene point -> screen point.

        Phase 6 adds ``Viewport.project(point3d)`` on the same principle, which is how
        2D labels track 3D geometry without the renderer becoming depth-aware (D5).
        """
        return self.matrix(frame).apply(point)


IDENTITY_CAMERA = Camera()
