"""Rendering: the backend protocol, the Skia backend, and the Project stage."""

from __future__ import annotations

from .backend import Backend, RenderContext
from .project import IDENTITY_CAMERA, Camera

__all__ = ["Backend", "Camera", "IDENTITY_CAMERA", "RenderContext", "SkiaBackend"]


def __getattr__(name: str) -> object:
    # Imported lazily so that `slate.ir` tooling and tests can run without skia.
    if name == "SkiaBackend":
        from .skia_backend import SkiaBackend

        return SkiaBackend
    raise AttributeError(name)
