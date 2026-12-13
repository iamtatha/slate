"""The composition root: IR in, video out.

Stage order (PLAN.md §4): Build -> Layout -> Plan -> Sample -> Project -> Raster ->
Encode. Build happens in ``slate.dsl``; everything from Plan onward happens here.

Stages Layout..Raster are pure functions of (IR state, frame size, theme), which is
what makes the phase-2 frame cache and hot reload tractable rather than aspirational.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import numpy as np

from .anim.plan import Timeline, plan
from .color import resolve as resolve_color
from .geom import Size
from .ir import SceneIR
from .nodes import handler
from .render.backend import Backend, RenderContext
from .render.project import Camera


def draw_snapshot(
    ir: SceneIR,
    state: dict[str, dict[str, Any]],
    backend: Backend,
    *,
    camera: Camera | None = None,
) -> None:
    """Rasterise one resolved state. Pure apart from the backend it writes to."""
    frame = Size(*ir.size)
    ctx = RenderContext(frame=frame, backend=backend)

    backend.begin_frame()
    backend.clear(resolve_color(ir.background))

    # -- Project stage (D5 seam 5): one place owns scene -> screen -------
    backend.save()
    backend.transform((camera or Camera()).matrix(frame))

    for key in ir.order:
        props = state.get(key)
        if props is None:
            continue
        node = handler(ir.types[key])
        if node.alpha(props, ctx) <= 0.0:
            continue
        backend.save()
        try:
            backend.transform(node.transform(props, ctx))
            node.draw(props, backend, ctx)
        finally:
            backend.restore()

    backend.restore()
    backend.end_frame()


def render_frames(
    ir: SceneIR,
    *,
    camera: Camera | None = None,
    backend: Backend | None = None,
    timeline: Timeline | None = None,
) -> Iterator[np.ndarray]:
    """Yield every frame of the scene as an RGBA array."""
    if backend is None:
        from .render.skia_backend import SkiaBackend

        backend = SkiaBackend(*ir.size)
    timeline = timeline or plan(ir)

    for index in range(ir.frame_count):
        t = index / ir.fps
        draw_snapshot(ir, timeline.sample(t), backend, camera=camera)
        yield backend.snapshot()


def render_frame_at(
    ir: SceneIR,
    t: float,
    *,
    camera: Camera | None = None,
    backend: Backend | None = None,
) -> np.ndarray:
    """Render a single instant. Used by stills, tests and the phase-2 preview."""
    if backend is None:
        from .render.skia_backend import SkiaBackend

        backend = SkiaBackend(*ir.size)
    draw_snapshot(ir, plan(ir).sample(t), backend, camera=camera)
    return backend.snapshot()


def render(
    ir: SceneIR,
    out: str | Path,
    *,
    camera: Camera | None = None,
    on_frame: Callable[[int, int], None] | None = None,
) -> Path:
    """Render a scene to a video file and return its path."""
    from .media.encode import VideoWriter

    out_path = Path(out)
    total = ir.frame_count
    with VideoWriter(out_path, ir.size, ir.fps) as writer:
        for index, frame in enumerate(render_frames(ir, camera=camera)):
            writer.write(frame)
            if on_frame is not None:
                on_frame(index + 1, total)
    return out_path
