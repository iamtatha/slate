"""Open node-type registry (D5 seam 3) and plugin loading (D5 seam 6).

Node types are *registered strings*, not a closed enum. Adding ``scene3d`` at phase 6,
or a third-party node type, must never require an IR major-version bump — which is only
true if nothing anywhere pattern-matches on an exhaustive list of types.

This module is a leaf: it imports nothing from Slate, so ``slate.ir`` stays ignorant of
node implementations and the import contracts in pyproject.toml hold.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TypeVar

_NODE_TYPES: dict[str, type] = {}
_plugins_loaded = False

T = TypeVar("T", bound=type)


def register_node_type(name: str, cls: type) -> None:
    existing = _NODE_TYPES.get(name)
    if existing is not None and existing is not cls:
        raise ValueError(
            f"node type {name!r} is already registered to {existing.__module__}."
            f"{existing.__qualname__}"
        )
    _NODE_TYPES[name] = cls


def node_type(name: str) -> Callable[[T], T]:
    """Class decorator form of :func:`register_node_type`."""

    def deco(cls: T) -> T:
        register_node_type(name, cls)
        cls.type_name = name  # type: ignore[attr-defined]
        return cls

    return deco


def get_node_type(name: str) -> type:
    load_plugins()
    try:
        return _NODE_TYPES[name]
    except KeyError:
        raise KeyError(
            f"unknown node type {name!r}; registered: {sorted(_NODE_TYPES)}"
        ) from None


def registered_types() -> dict[str, type]:
    load_plugins()
    return dict(_NODE_TYPES)


def load_plugins() -> None:
    """Load node types advertised on the ``slate.nodes`` entry point group.

    Built-in nodes come through this same path on purpose (D7): if the plugin
    mechanism breaks, the built-ins break too, so it cannot rot unnoticed.
    """
    global _plugins_loaded
    if _plugins_loaded:
        return
    _plugins_loaded = True  # set first: a failing plugin must not cause a retry loop

    from importlib.metadata import entry_points

    for ep in entry_points(group="slate.nodes"):
        try:
            ep.load()()
        except Exception as exc:  # pragma: no cover - depends on installed plugins
            import warnings

            warnings.warn(
                f"slate: failed to load node plugin {ep.name!r}: {exc}",
                RuntimeWarning,
                stacklevel=2,
            )

    if not _NODE_TYPES:
        # Running from a source checkout with no installed metadata: the entry point
        # above found nothing. Import the built-ins directly so `python -c "import
        # slate"` works without an install. tests/test_plugins.py asserts the real
        # entry point resolves, so this fallback cannot mask a broken declaration.
        from . import nodes

        nodes.register()


def _reset_for_tests() -> None:
    global _plugins_loaded
    _NODE_TYPES.clear()
    _plugins_loaded = False
