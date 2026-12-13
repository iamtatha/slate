"""D5 seam 6 and D7: the plugin path is how built-ins load, so it cannot rot."""

from importlib.metadata import entry_points

import pytest

from slate import registered_types
from slate.geom import Size
from slate.nodes import NodeType, handler
from slate.registry import get_node_type, node_type, register_node_type


def test_the_builtin_entry_point_is_declared():
    """Guards the fallback in registry.load_plugins from masking a broken declaration."""
    names = {ep.name for ep in entry_points(group="slate.nodes")}
    assert "builtin" in names, (
        "the builtin node entry point is missing — reinstall the package, or the "
        "source-checkout fallback is hiding a broken pyproject declaration"
    )


def test_builtin_types_are_registered():
    assert {"text", "rect", "circle", "line"} <= set(registered_types())


def test_handlers_are_shared_instances():
    assert handler("circle") is handler("circle")


def test_handler_implements_the_contract():
    node = handler("rect")
    for method in ("measure", "arrange", "draw", "diff", "transition_kinds"):
        assert callable(getattr(node, method))


def test_colour_properties_are_declared_for_cross_fading():
    assert handler("circle").transition_kinds() == {
        "fill": "color",
        "stroke": "color",
    }


def test_diff_reports_changed_properties():
    assert handler("circle").diff({"r": 1}, {"r": 2}) == ["r"]
    assert handler("circle").diff({"r": 1}, {"r": 1}) == []


def test_unknown_node_types_list_what_exists():
    with pytest.raises(KeyError, match="unknown node type"):
        get_node_type("hologram")


def test_third_party_types_register_the_same_way():
    @node_type("test-blob")
    class Blob(NodeType):
        defaults = {**NodeType.defaults, "size": 10.0}

        def measure(self, props, ctx):
            return Size(props["size"], props["size"])

        def draw(self, props, backend, ctx):
            pass

    assert get_node_type("test-blob") is Blob
    assert Blob.type_name == "test-blob"
    assert handler("test-blob").measure({"size": 4.0}, None) == Size(4.0, 4.0)


def test_registering_a_name_twice_is_rejected():
    class A(NodeType):
        pass

    class B(NodeType):
        pass

    register_node_type("test-dup", A)
    register_node_type("test-dup", A)  # idempotent for the same class
    with pytest.raises(ValueError, match="already registered"):
        register_node_type("test-dup", B)


def test_non_nodetype_registrations_are_caught_at_use():
    register_node_type("test-bogus", dict)
    with pytest.raises(TypeError, match="must subclass NodeType"):
        handler("test-bogus")
