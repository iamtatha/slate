"""Node types. Built-ins register through the same entry point third parties use (D7)."""

from __future__ import annotations

from functools import cache

from ..registry import get_node_type
from .base import NodeType

__all__ = ["NodeType", "handler", "register"]


def register() -> None:
    """Entry point target for the ``builtin`` node plugin.

    Importing the module is what registers the types, via the ``@node_type``
    decorators it applies at import time.
    """
    from . import builtin  # noqa: F401


@cache
def handler(type_name: str) -> NodeType:
    """Return the shared, stateless handler instance for a node type."""
    cls = get_node_type(type_name)
    if not issubclass(cls, NodeType):
        raise TypeError(
            f"node type {type_name!r} ({cls.__qualname__}) must subclass NodeType"
        )
    return cls()
