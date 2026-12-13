"""The state model is the whole trick, so it gets the most tests."""

import pytest

from slate.anim.plan import plan
from slate.dsl import Scene, clear_registry, get_scene, registered_scenes, scene


@pytest.fixture(autouse=True)
def _clean_registry():
    clear_registry()
    yield
    clear_registry()


def build(fn, **kw) -> "object":
    s = Scene("t", size=(100, 100), **kw)
    fn(s)
    return s.build()


# -- the construct -> mutate -> beat shape ------------------------------


def test_mutation_before_the_first_beat_still_animates():
    """The regression that mattered: mutations are pending even pre-beat.

    construct -> mutate -> beat() is the single most common shape in a scene. If the
    mutation were folded into the opening state, the beat would animate nothing.
    """

    def s(sc):
        dot = sc.circle(r=10, x=0)
        dot.x = 100
        sc.beat(1.0, hold=0.0)

    tl = plan(build(s))
    assert tl.sample(0.0)["circle1"]["x"] == 0
    assert 0 < tl.sample(0.5)["circle1"]["x"] < 100
    assert tl.sample(1.0)["circle1"]["x"] == 100


def test_a_property_set_for_the_first_time_eases_from_its_default():
    """Setting scale at beat 2 must ease from 1.0, not jump to the new value."""

    def s(sc):
        box = sc.rect(10, 10)
        box.x = 50
        sc.beat(1.0, hold=0.0)
        box.scale = 0.5
        sc.beat(1.0, hold=0.0, easing="linear")

    tl = plan(build(s))
    assert tl.sample(1.0)["rect1"]["scale"] == 1.0
    assert tl.sample(1.5)["rect1"]["scale"] == pytest.approx(0.75)
    assert tl.sample(2.0)["rect1"]["scale"] == pytest.approx(0.5)


def test_constructor_values_are_the_opening_state():
    def s(sc):
        sc.circle(r=42, x=7)
        sc.wait(1.0)

    assert plan(build(s)).sample(0.0)["circle1"]["r"] == 42


# -- appearing and departing --------------------------------------------


def test_a_node_created_after_a_beat_fades_in():
    def s(sc):
        sc.circle(r=10)
        sc.beat(1.0, hold=0.0)
        sc.rect(10, 10, key="late")
        sc.beat(1.0, hold=0.0, easing="linear")

    tl = plan(build(s))
    assert "late" not in tl.sample(0.5)
    assert tl.sample(1.5)["late"]["opacity"] == pytest.approx(0.5)
    assert tl.sample(2.0)["late"]["opacity"] == pytest.approx(1.0)


def test_a_removed_node_fades_out():
    def s(sc):
        dot = sc.circle(r=10)
        sc.beat(1.0, hold=0.0)
        sc.remove(dot)
        sc.beat(1.0, hold=0.0, easing="linear")

    tl = plan(build(s))
    assert tl.sample(1.5)["circle1"]["opacity"] == pytest.approx(0.5)
    assert tl.sample(2.0).get("circle1", {}).get("opacity", 0) == pytest.approx(0.0)


def test_removing_before_any_beat_means_it_never_appears():
    def s(sc):
        dot = sc.circle(r=10)
        sc.remove(dot)
        sc.wait(1.0)

    assert plan(build(s)).sample(0.0) == {}


# -- beats and holds (D6) -----------------------------------------------


def test_duration_and_hold_are_separate():
    def s(sc):
        sc.circle()
        sc.beat(0.8, hold=2.0)

    ir = build(s)
    assert ir.beats[0].duration == 0.8
    assert ir.beats[0].hold == 2.0
    assert ir.duration == pytest.approx(2.8)


def test_wait_holds_without_committing():
    def s(sc):
        dot = sc.circle(x=0)
        dot.x = 50          # left pending
        sc.wait(1.0)
        sc.beat(1.0, hold=0.0)

    ir = build(s)
    assert ir.beats[0].label == "wait"
    # The pending change survives the wait and commits on the following beat.
    assert plan(ir).sample(1.0)["circle1"]["x"] == 0
    assert plan(ir).sample(2.0)["circle1"]["x"] == 50


def test_a_beat_with_nothing_pending_is_a_pure_hold():
    def s(sc):
        sc.circle(x=10)
        sc.beat(0.5, hold=0.5)

    tl = plan(build(s))
    assert tl.sample(0.0)["circle1"]["x"] == tl.sample(1.0)["circle1"]["x"] == 10


# -- authoring errors ---------------------------------------------------


def test_uncommitted_changes_at_the_end_are_an_error():
    s = Scene("t")
    dot = s.circle()
    s.beat(1.0)
    dot.x = 999
    with pytest.raises(RuntimeError, match="uncommitted changes to circle1"):
        s.build()


def test_duplicate_keys_are_rejected():
    s = Scene("t")
    s.circle(key="dot")
    with pytest.raises(ValueError, match="duplicate node key 'dot'"):
        s.rect(key="dot")


def test_unknown_property_reads_are_an_error():
    s = Scene("t")
    dot = s.circle()
    with pytest.raises(AttributeError, match="no property 'wobble'"):
        _ = dot.wobble


def test_reading_a_property_sees_the_pending_value():
    s = Scene("t")
    dot = s.circle(r=10)
    assert dot.r == 10
    dot.r = 20
    assert dot.r == 20


def test_set_chains():
    s = Scene("t")
    dot = s.circle().set(r=5, x=1)
    assert (dot.r, dot.x) == (5, 1)


# -- registry (D9) ------------------------------------------------------


def test_scene_registers_bare_and_with_arguments():
    @scene
    def plain(s):
        s.wait(1.0)

    @scene(name="renamed", size=(640, 360), fps=24)
    def original(s):
        s.wait(1.0)

    assert set(registered_scenes()) == {"plain", "renamed"}
    defn = get_scene("renamed")
    assert (defn.size, defn.fps) == ((640, 360), 24)
    assert defn.build().size == (640, 360)


def test_helpers_beside_scenes_are_not_registered():
    def helper(s):  # not decorated
        s.circle()

    @scene
    def real(s):
        helper(s)
        s.wait(1.0)

    assert list(registered_scenes()) == ["real"]


def test_unknown_scene_name_lists_what_exists():
    @scene
    def only(s):
        s.wait(1.0)

    with pytest.raises(KeyError, match="registered: only"):
        get_scene("missing")


def test_build_can_override_size_for_responsive_export():
    @scene(size=(1920, 1080))
    def wide(s):
        s.circle()
        s.wait(1.0)

    assert get_scene("wide").build(size=(1080, 1920)).size == (1080, 1920)
