import math

import pytest

from slate.geom import Mat4, Rect, Size, Vec2, compose


def test_identity_is_a_no_op():
    p = Vec2(3, 7)
    assert Mat4.identity().apply(p) == p
    assert Mat4.identity().is_identity


def test_translate_and_scale():
    assert Mat4.translate(10, -4).apply(Vec2(1, 1)) == Vec2(11, -3)
    assert Mat4.scale(2, 3).apply(Vec2(2, 2)) == Vec2(4, 6)


def test_rotate_z_quarter_turn():
    out = Mat4.rotate_z(math.pi / 2).apply(Vec2(1, 0))
    assert out.x == pytest.approx(0, abs=1e-12)
    assert out.y == pytest.approx(1, abs=1e-12)


def test_compose_applies_right_to_left():
    # compose(translate, scale) should scale first, then translate.
    m = compose(Mat4.translate(100, 0), Mat4.scale(2))
    assert m.apply(Vec2(5, 0)) == Vec2(110, 0)


def test_rotation_about_a_point_round_trips():
    centre = Vec2(50, 50)
    m = compose(
        Mat4.translate(centre.x, centre.y),
        Mat4.rotate_z(math.pi),
        Mat4.translate(-centre.x, -centre.y),
    )
    out = m.apply(Vec2(60, 50))
    assert out.x == pytest.approx(40)
    assert out.y == pytest.approx(50)


def test_rows_round_trip():
    m = compose(Mat4.translate(3, 4), Mat4.scale(2))
    assert Mat4.from_rows(m.to_rows()) == m


def test_bad_matrix_size_is_rejected():
    with pytest.raises(ValueError, match="16 values"):
        Mat4((1.0, 0.0))


def test_rect_geometry():
    r = Rect(10, 20, 100, 50)
    assert r.center == Vec2(60, 45)
    assert (r.right, r.bottom) == (110, 70)
    assert r.inset(5) == Rect(15, 25, 90, 40)


def test_size_defaults():
    assert Size() == Size(0.0, 0.0)
