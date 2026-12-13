"""Video encoding.

``imageio-ffmpeg`` bundles a static ffmpeg binary, so there is no system ffmpeg to
install. (Manim reaches the same place via PyAV — this is not a differentiator, just a
requirement; see FEATURES.md §11.)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import imageio_ffmpeg
import numpy as np

CONTAINER_CODECS = {
    ".mp4": "libx264",
    ".mov": "libx264",
    ".webm": "libvpx-vp9",
    ".mkv": "libx264",
}


class VideoWriter:
    """Streams RGBA frames into a video file."""

    def __init__(
        self,
        path: str | Path,
        size: tuple[int, int],
        fps: int = 30,
        *,
        quality: int = 8,
        codec: str | None = None,
    ):
        self.path = Path(path)
        self.size = size
        self.fps = fps
        self.frames_written = 0
        suffix = self.path.suffix.lower()
        if codec is None:
            codec = CONTAINER_CODECS.get(suffix)
            if codec is None:
                raise ValueError(
                    f"unsupported container {suffix!r}; "
                    f"known: {sorted(CONTAINER_CODECS)}"
                )
        self._codec = codec
        self._writer: Any | None = None

    def __enter__(self) -> VideoWriter:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._writer = imageio_ffmpeg.write_frames(
            str(self.path),
            self.size,
            pix_fmt_in="rgba",
            fps=self.fps,
            quality=self._quality_for_codec(),
            codec=self._codec,
            # Exact dimensions: we would rather fail on an odd size than silently
            # letting ffmpeg resize the composition out from under the layout.
            macro_block_size=1,
        )
        self._writer.send(None)
        return self

    def _quality_for_codec(self) -> int:
        return 8

    def write(self, frame: np.ndarray) -> None:
        if self._writer is None:
            raise RuntimeError("VideoWriter must be used as a context manager")
        if frame.shape[1] != self.size[0] or frame.shape[0] != self.size[1]:
            raise ValueError(
                f"frame is {frame.shape[1]}x{frame.shape[0]}, expected "
                f"{self.size[0]}x{self.size[1]}"
            )
        self._writer.send(np.ascontiguousarray(frame))
        self.frames_written += 1

    def __exit__(self, *exc: object) -> None:
        if self._writer is not None:
            self._writer.close()
            self._writer = None


def write_png(path: str | Path, frame: np.ndarray) -> Path:
    """Write a single RGBA frame to PNG, for stills and snapshot tests."""
    import skia

    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    image = skia.Image.fromarray(frame, colorType=skia.kRGBA_8888_ColorType)
    data = image.encodeToData(skia.kPNG, 100)
    if data is None:
        raise OSError(f"failed to encode {out}")
    out.write_bytes(bytes(data))
    return out
