import pytest

from slate.ir import IR_VERSION, Beat, SceneIR


def make_ir(**kw) -> SceneIR:
    defaults = dict(
        name="t",
        order=["a"],
        types={"a": "circle"},
        snapshots=[{"a": {"x": 0}}, {"a": {"x": 10}}],
        beats=[Beat(1.0, 0.5)],
    )
    return SceneIR(**{**defaults, **kw})


def test_snapshot_count_must_match_beats():
    with pytest.raises(ValueError, match="expected 2 snapshots"):
        SceneIR(name="t", snapshots=[{}], beats=[Beat(1.0, 0.0)] )


def test_a_still_needs_one_snapshot_and_no_beats():
    ir = SceneIR(name="still", snapshots=[{}])
    assert ir.duration == 0.0
    assert ir.frame_count == 1  # always at least one frame


def test_duration_and_frame_count():
    ir = make_ir(fps=30)
    assert ir.duration == pytest.approx(1.5)
    assert ir.frame_count == 45


def test_beat_total_is_duration_plus_hold():
    assert Beat(1.25, 0.75).total == pytest.approx(2.0)


def test_json_round_trip_preserves_everything():
    ir = make_ir(beats=[Beat(1.0, 0.5, label="first", easing="out-back")])
    again = SceneIR.from_json(ir.to_json())
    assert again.to_dict() == ir.to_dict()
    assert again.beats[0].easing == "out-back"
    assert again.beats[0].label == "first"


def test_round_trip_keeps_size_as_a_tuple():
    again = SceneIR.from_json(make_ir(size=(1280, 720)).to_json())
    assert again.size == (1280, 720)


def test_future_major_version_is_refused():
    data = make_ir().to_dict()
    data["version"] = "99.0"
    with pytest.raises(ValueError, match="not readable"):
        SceneIR.from_dict(data)


def test_current_version_is_accepted():
    data = make_ir().to_dict()
    assert data["version"] == IR_VERSION
    assert SceneIR.from_dict(data).version == IR_VERSION


def test_with_size_leaves_the_original_alone():
    ir = make_ir(size=(1920, 1080))
    wide = ir.with_size((1080, 1920))
    assert wide.size == (1080, 1920)
    assert ir.size == (1920, 1080)
    assert wide.snapshots == ir.snapshots
