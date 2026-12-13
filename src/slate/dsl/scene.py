"""The authoring surface: ``Scene``, node handles, and the ``@scene`` registry.

The state model, which is the whole trick (PLAN.md §3, D6):

* **Creating** a node establishes it in the current committed state. Create before the
  first ``beat()`` and it is simply there at t=0; create after one and it fades in over
  the next beat.
* **Mutating** a property is always pending. It stays pending until a ``beat()``
  commits it, and the beat animates the difference.

So the common shape — construct, mutate, ``beat()`` — animates from the constructor
values to the mutated ones, which is what an author means by it.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

from ..geom import Vec2
from ..ir import Beat, SceneIR, Snapshot

#: Phase 1 moves these onto the Theme object.
DEFAULT_TRANSITION = 0.5
DEFAULT_HOLD = 0.8


class Handle:
    """A reference to one node. Attribute writes are buffered until the next beat."""

    __slots__ = ("_scene", "_key")

    def __init__(self, scene: Scene, key: str):
        object.__setattr__(self, "_scene", scene)
        object.__setattr__(self, "_key", key)

    @property
    def key(self) -> str:
        return self._key

    @property
    def type(self) -> str:
        return self._scene._types[self._key]

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        return self._scene._get(self._key, name)

    def __setattr__(self, name: str, value: Any) -> None:
        if name.startswith("_"):
            object.__setattr__(self, name, value)
            return
        self._scene._set(self._key, name, value)

    def set(self, **props: Any) -> Handle:
        """Set several properties at once; returns self so calls can chain."""
        for name, value in props.items():
            self._scene._set(self._key, name, value)
        return self

    def __repr__(self) -> str:
        return f"<{self.type} {self._key!r}>"


class Scene:
    """Collects nodes, state and beats, then emits :class:`~slate.ir.SceneIR`."""

    def __init__(
        self,
        name: str,
        *,
        size: tuple[int, int] = (1920, 1080),
        fps: int = 30,
        background: str = "bg",
    ):
        self.name = name
        self.size = size
        self.fps = fps
        self.background = background

        self._order: list[str] = []
        self._types: dict[str, str] = {}
        self._committed: Snapshot = {}
        self._pending: dict[str, dict[str, Any]] = {}
        self._snapshots: list[Snapshot] = []
        self._beats: list[Beat] = []
        self._counters: dict[str, int] = {}
        self._opening_captured = False

    # -- frame helpers --------------------------------------------------
    @property
    def width(self) -> int:
        return self.size[0]

    @property
    def height(self) -> int:
        return self.size[1]

    @property
    def center(self) -> Vec2:
        return Vec2(self.size[0] / 2, self.size[1] / 2)

    # -- node creation --------------------------------------------------
    def node(self, type_name: str, *, key: str | None = None, **props: Any) -> Handle:
        """Create a node of any registered type — including third-party ones."""
        if key is None:
            n = self._counters.get(type_name, 0) + 1
            self._counters[type_name] = n
            key = f"{type_name}{n}"
        if key in self._types:
            raise ValueError(f"duplicate node key {key!r} in scene {self.name!r}")

        self._order.append(key)
        self._types[key] = type_name
        # Creation commits immediately. Nodes created after a beat are absent from the
        # already-captured snapshot, so the planner sees them as appearing and fades
        # them in; nodes created before the first beat are part of the opening state.
        self._committed[key] = {k: v for k, v in props.items() if v is not None}
        return Handle(self, key)

    def text(self, text: str, **props: Any) -> Handle:
        props.setdefault("x", self.size[0] / 2)
        props.setdefault("y", self.size[1] / 2)
        return self.node("text", text=text, **props)

    def title(self, text: str, **props: Any) -> Handle:
        props.setdefault("size", 64.0)
        props.setdefault("weight", 700)
        props.setdefault("x", self.size[0] / 2)
        props.setdefault("y", self.size[1] * 0.16)
        return self.node("text", text=text, **props)

    def rect(self, w: float = 100.0, h: float = 100.0, **props: Any) -> Handle:
        props.setdefault("x", self.size[0] / 2)
        props.setdefault("y", self.size[1] / 2)
        return self.node("rect", w=w, h=h, **props)

    def circle(self, r: float = 50.0, **props: Any) -> Handle:
        props.setdefault("x", self.size[0] / 2)
        props.setdefault("y", self.size[1] / 2)
        return self.node("circle", r=r, **props)

    def line(self, x: float, y: float, x2: float, y2: float, **props: Any) -> Handle:
        return self.node("line", x=x, y=y, x2=x2, y2=y2, **props)

    def remove(self, handle: Handle) -> None:
        """Drop a node.

        Removed after a beat, it fades out over the next one. Removed before the first
        beat, it simply never appears.
        """
        self._pending.pop(handle.key, None)
        self._committed.pop(handle.key, None)

    # -- state ----------------------------------------------------------
    def _capture_opening(self) -> None:
        if not self._opening_captured:
            self._opening_captured = True
            self._snapshots.append(_clone(self._committed))

    def _get(self, key: str, name: str) -> Any:
        if key in self._pending and name in self._pending[key]:
            return self._pending[key][name]
        if key in self._committed and name in self._committed[key]:
            return self._committed[key][name]
        from ..nodes import handler

        defaults = handler(self._types[key]).defaults
        if name in defaults:
            return defaults[name]
        raise AttributeError(
            f"{self._types[key]} node {key!r} has no property {name!r}"
        )

    def _set(self, key: str, name: str, value: Any) -> None:
        if key not in self._types:
            raise KeyError(f"unknown node {key!r}")
        # Mutations are *always* pending, including before the first beat: the usual
        # shape is construct -> mutate -> beat(), and that beat must animate the
        # difference rather than the mutation being folded into the opening state.
        self._pending.setdefault(key, {})[name] = value

    @property
    def has_pending(self) -> bool:
        return any(props for props in self._pending.values())

    # -- time -----------------------------------------------------------
    def beat(
        self,
        duration: float | None = None,
        *,
        hold: float | None = None,
        easing: str | None = None,
        label: str | None = None,
    ) -> None:
        """Commit pending changes and animate the diff (D6).

        ``duration`` is how fast things change; ``hold`` is how long they then sit
        still. A ``beat()`` with nothing pending is a pure hold.
        """
        self._capture_opening()
        for key, props in self._pending.items():
            self._committed.setdefault(key, {}).update(props)
        # Nodes removed via remove() are already gone from _committed; departing nodes
        # are detected by the planner as keys present in the previous snapshot only.
        for key in list(self._committed):
            if key not in self._types:  # pragma: no cover - defensive
                del self._committed[key]
        self._pending.clear()

        self._snapshots.append(_clone(self._committed))
        self._beats.append(
            Beat(
                duration=DEFAULT_TRANSITION if duration is None else float(duration),
                hold=DEFAULT_HOLD if hold is None else float(hold),
                label=label,
                easing=easing,
            )
        )

    def wait(self, seconds: float) -> None:
        """Hold without committing anything."""
        self._capture_opening()
        self._snapshots.append(_clone(self._committed))
        self._beats.append(Beat(duration=0.0, hold=float(seconds), label="wait"))

    # -- output ---------------------------------------------------------
    def build(self) -> SceneIR:
        if self.has_pending:
            stale = sorted(k for k, v in self._pending.items() if v)
            raise RuntimeError(
                f"scene {self.name!r} ends with uncommitted changes to "
                f"{', '.join(stale)}. Add a beat() after the last change, or use "
                f"wait() if you meant to discard them."
            )
        snapshots = self._snapshots or [_clone(self._committed)]
        return SceneIR(
            name=self.name,
            size=self.size,
            fps=self.fps,
            background=self.background,
            order=list(self._order),
            types=dict(self._types),
            snapshots=[self._with_defaults(s) for s in snapshots],
            beats=list(self._beats),
        )

    def _with_defaults(self, snapshot: Snapshot) -> Snapshot:
        """Fill every present node's props with its type defaults.

        Without this, a property set for the first time mid-scene has no value to
        animate *from* and snaps instead: setting ``box.scale = 0.4`` at beat 2 must
        ease from the default 1.0, not jump. Filling it here rather than in the planner
        keeps the IR self-describing, so a serialised scene renders identically to the
        one that produced it — which the phase-7 YAML front end depends on.

        Only nodes already present are filled; absent nodes stay absent, since that is
        how the planner recognises a node as appearing and fades it in.
        """
        from ..nodes import handler

        return {
            key: {**handler(self._types[key]).defaults, **props}
            for key, props in snapshot.items()
        }


def _clone(snapshot: Snapshot) -> Snapshot:
    return {key: dict(props) for key, props in snapshot.items()}


# -- registry (D9) ------------------------------------------------------


@dataclass(frozen=True, slots=True)
class SceneDef:
    name: str
    fn: Callable[[Scene], None]
    size: tuple[int, int]
    fps: int
    background: str
    source: str | None = None

    def build(self, *, size: tuple[int, int] | None = None) -> SceneIR:
        s = Scene(
            self.name,
            size=size or self.size,
            fps=self.fps,
            background=self.background,
        )
        self.fn(s)
        return s.build()


_REGISTRY: dict[str, SceneDef] = {}


def scene(
    fn: Callable[[Scene], None] | None = None,
    *,
    name: str | None = None,
    size: tuple[int, int] = (1920, 1080),
    fps: int = 30,
    background: str = "bg",
) -> Any:
    """Register a scene. Usable bare (``@scene``) or with arguments.

    D9: explicit registration, so helper functions can live beside scenes without
    being mistaken for them, and so ``slate render file.py::name`` has something to
    address.
    """

    def wrap(func: Callable[[Scene], None]) -> Callable[[Scene], None]:
        scene_name = name or func.__name__
        try:
            source = inspect.getsourcefile(func)
        except TypeError:  # pragma: no cover - builtins
            source = None
        _REGISTRY[scene_name] = SceneDef(
            name=scene_name,
            fn=func,
            size=size,
            fps=fps,
            background=background,
            source=source,
        )
        return func

    return wrap(fn) if fn is not None else wrap


def registered_scenes() -> dict[str, SceneDef]:
    return dict(_REGISTRY)


def get_scene(name: str) -> SceneDef:
    try:
        return _REGISTRY[name]
    except KeyError:
        known = ", ".join(sorted(_REGISTRY)) or "none"
        raise KeyError(f"no scene named {name!r}; registered: {known}") from None


def clear_registry() -> None:
    _REGISTRY.clear()


def iter_scenes() -> Iterator[SceneDef]:
    return iter(_REGISTRY.values())
