import numpy as np
import pytest

from slate import Camera, render, render_frame_at, render_frames
from slate.color import PALETTE
from slate.dsl import Scene
from slate.media.encode import write_png

BG = np.array([int(c * 255) for c in PALETTE["bg"].as_tuple()[:3]])


def rgb(frame: np.ndarray, x: int, y: int) -> np.ndarray:
    return frame[y, x, :3].astype(int)


def solid_scene() -> "object":
    s = Scene("solid", size=(64, 64), fps=10)
    s.rect(32, 32, fill="#FF0000", x=32, y=32)
    s.wait(0.5)
    return s.build()


def test_frame_has_the_expected_shape_and_background():
    frame = render_frame_at(solid_scene(), 0.0)
    assert frame.shape == (64, 64, 4)
    assert rgb(frame, 2, 2) == pytest.approx(BG, abs=2)


def test_a_filled_rect_lands_where_it_was_put():
    frame = render_frame_at(solid_scene(), 0.0)
    assert rgb(frame, 32, 32) == pytest.approx([255, 0, 0], abs=2)
    # Just outside the 32x32 box centred at (32, 32).
    assert rgb(frame, 48, 48) == pytest.approx(BG, abs=2)


def test_opacity_blends_towards_the_background():
    s = Scene("fade", size=(32, 32), fps=10)
    s.rect(32, 32, fill="#FFFFFF", x=16, y=16, opacity=0.5)
    s.wait(0.2)
    mid = rgb(render_frame_at(s.build(), 0.0), 16, 16)
    assert all(BG[i] < mid[i] < 255 for i in range(3))


def test_frame_count_matches_duration_times_fps():
    ir = solid_scene()
    assert len(list(render_frames(ir))) == ir.frame_count == 5


def test_camera_zoom_scales_content_about_the_frame_centre():
    ir = solid_scene()
    zoomed = render_frame_at(ir, 0.0, camera=Camera(zoom=2.0))
    # At 2x the 32px box covers 64px, so a previously empty corner is now red.
    assert rgb(zoomed, 48, 48) == pytest.approx([255, 0, 0], abs=2)


def test_rendering_is_deterministic():
    """Precondition for the snapshot tests in FEATURES.md §8."""
    a = render_frame_at(solid_scene(), 0.2)
    b = render_frame_at(solid_scene(), 0.2)
    assert np.array_equal(a, b)


def test_zero_opacity_nodes_are_skipped_entirely():
    s = Scene("hidden", size=(32, 32), fps=10)
    s.rect(32, 32, fill="#FFFFFF", x=16, y=16, opacity=0.0)
    s.wait(0.2)
    assert rgb(render_frame_at(s.build(), 0.0), 16, 16) == pytest.approx(BG, abs=2)


def test_text_renders_some_ink():
    s = Scene("txt", size=(240, 80), fps=10)
    s.text("hello", size=40, color="fg", x=120, y=40)
    s.wait(0.2)
    frame = render_frame_at(s.build(), 0.0)
    brightness = frame[:, :, :3].mean(axis=2)
    assert (brightness > BG.mean() + 40).sum() > 50


def test_render_writes_a_playable_file(tmp_path):
    out = render(solid_scene(), tmp_path / "out.mp4")
    assert out.exists() and out.stat().st_size > 1000


def test_unknown_container_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="unsupported container"):
        render(solid_scene(), tmp_path / "out.flv")


def test_png_still_round_trips(tmp_path):
    frame = render_frame_at(solid_scene(), 0.0)
    path = write_png(tmp_path / "f.png", frame)
    assert path.exists() and path.stat().st_size > 100
