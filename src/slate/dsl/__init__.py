"""Authoring API. Builder objects that emit IR — the only public surface."""

from __future__ import annotations

from .scene import (
    Handle,
    Scene,
    SceneDef,
    clear_registry,
    get_scene,
    registered_scenes,
    scene,
)

__all__ = [
    "Handle",
    "Scene",
    "SceneDef",
    "clear_registry",
    "get_scene",
    "registered_scenes",
    "scene",
]
