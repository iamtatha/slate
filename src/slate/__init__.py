"""Slate — make technical explainer videos in Python.

Say what changes; Slate works out the motion.

    from slate import scene

    @scene(size=(1280, 720))
    def hello(s):
        title = s.title("hello from slate")
        dot = s.circle(r=56, color="accent", x=200)
        dot.x = s.width - 200
        s.beat(1.5)

Then ``slate render hello.py`` writes an mp4.
"""

from __future__ import annotations

from .color import Color
from .color import resolve as resolve_color
from .dsl import Handle, Scene, SceneDef, get_scene, registered_scenes, scene
from .geom import Mat4, Rect, Size, Vec2
from .ir import IR_VERSION, Beat, SceneIR
from .pipeline import render, render_frame_at, render_frames
from .registry import node_type, register_node_type, registered_types
from .render.project import Camera

__version__ = "0.0.1"

__all__ = [
    "Beat",
    "Camera",
    "Color",
    "Handle",
    "IR_VERSION",
    "Mat4",
    "Rect",
    "Scene",
    "SceneDef",
    "SceneIR",
    "Size",
    "Vec2",
    "__version__",
    "get_scene",
    "node_type",
    "register_node_type",
    "registered_scenes",
    "registered_types",
    "render",
    "render_frame_at",
    "render_frames",
    "resolve_color",
    "scene",
]
