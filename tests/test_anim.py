import pytest

from slate.anim import easing
from slate.anim.interpolate import interpolate
from slate.color import Color


def test_numbers_interpolate():
    assert interpolate(0, 10, 0.25) == pytest.approx(2.5)


def test_endpoints_are_exact():
    assert interpolate(3, 9, 0.0) == 3
    assert interpolate(3, 9, 1.0) == 9


def test_overshoot_is_not_clamped():
    """out-back must be able to pass the target and settle back."""
    assert interpolate(0, 100, 1.1) == pytest.approx(110)
    assert interpolate(0, 100, -0.1) == pytest.approx(-10)


def test_colours_blend_channelwise():
    out = interpolate(Color(0, 0, 0, 1), Color(1, 1, 1, 1), 0.5)
    assert (out.r, out.g, out.b) == pytest.approx((0.5, 0.5, 0.5))


def test_colour_channels_stay_in_gamut_when_overshooting():
    out = interpolate(Color(0, 0, 0, 1), Color(1, 1, 1, 1), 1.4)
    assert (out.r, out.g, out.b, out.a) == pytest.approx((1.0, 1.0, 1.0, 1.0))


def test_strings_step_at_the_midpoint():
    assert interpolate("a", "b", 0.49) == "a"
    assert interpolate("a", "b", 0.5) == "b"


def test_mismatched_types_step_rather_than_raising():
    assert interpolate(5, "five", 0.9) == "five"


def test_none_steps():
    assert interpolate(None, 5, 0.2) is None
    assert interpolate(None, 5, 0.8) == 5


def test_sequences_interpolate_elementwise():
    assert interpolate((0, 0), (10, 20), 0.5) == pytest.approx((5.0, 10.0))


def test_sequences_of_different_length_step():
    assert interpolate((0, 0), (1, 2, 3), 0.9) == (1, 2, 3)


@pytest.mark.parametrize("name", sorted(easing.EASINGS))
def test_every_easing_is_anchored_at_both_ends(name):
    fn = easing.get(name)
    assert fn(0.0) == pytest.approx(0.0, abs=1e-9)
    assert fn(1.0) == pytest.approx(1.0, abs=1e-9)


def test_out_back_actually_overshoots():
    assert max(easing.get("out-back")(i / 50) for i in range(51)) > 1.0


def test_unknown_easing_names_are_rejected():
    with pytest.raises(KeyError, match="unknown easing"):
        easing.get("warp-speed")


def test_default_easing_resolves():
    assert easing.get(None) is easing.EASINGS[easing.DEFAULT_EASING]
