import json

import pytest

from slate.cli import main, parse_target
from slate.dsl import clear_registry

SCENE_FILE = '''
from slate import scene

@scene(size=(64, 64), fps=10)
def alpha(s):
    s.circle(r=8)
    s.wait(0.3)

@scene(size=(64, 64), fps=10)
def beta(s):
    s.rect(8, 8)
    s.wait(0.2)
'''


@pytest.fixture
def scene_file(tmp_path):
    clear_registry()
    path = tmp_path / "scenes.py"
    path.write_text(SCENE_FILE)
    yield path
    clear_registry()


def test_parse_target_splits_scene_addressing():
    path, name = parse_target("scenes/talk.py::intro")
    assert (path.name, name) == ("talk.py", "intro")
    assert parse_target("scenes/talk.py")[1] is None


def test_scenes_lists_everything(scene_file, capsys):
    assert main(["scenes", str(scene_file)]) == 0
    out = capsys.readouterr().out
    assert "alpha" in out and "beta" in out
    assert "64x64" in out


def test_ir_emits_valid_json_for_one_scene(scene_file, capsys):
    assert main(["ir", f"{scene_file}::alpha"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["name"] == "alpha"
    assert data["types"] == {"circle1": "circle"}


def test_scene_can_be_named_positionally(scene_file, capsys):
    assert main(["ir", str(scene_file), "beta"]) == 0
    assert json.loads(capsys.readouterr().out)["name"] == "beta"


def test_render_writes_one_file_per_scene(scene_file, tmp_path, capsys):
    out_dir = tmp_path / "out"
    assert main(["render", str(scene_file), "-o", str(out_dir)]) == 0
    capsys.readouterr()
    assert (out_dir / "alpha.mp4").exists()
    assert (out_dir / "beta.mp4").exists()


def test_render_respects_quality_and_fps(scene_file, tmp_path, capsys):
    out_dir = tmp_path / "out"
    assert main(
        ["render", f"{scene_file}::alpha", "-o", str(out_dir), "-q", "low", "--fps", "5"]
    ) == 0
    assert "854x480" in capsys.readouterr().out


def test_still_writes_a_png(scene_file, tmp_path, capsys):
    out_dir = tmp_path / "stills"
    assert main(["still", f"{scene_file}::alpha", "--at", "0.1", "-o", str(out_dir)]) == 0
    capsys.readouterr()
    assert (out_dir / "alpha-0.1s.png").exists()


def test_missing_file_fails_clearly(tmp_path):
    with pytest.raises(SystemExit, match="no such file"):
        main(["scenes", str(tmp_path / "nope.py")])


def test_unknown_scene_name_fails_clearly(scene_file):
    with pytest.raises(SystemExit, match="no scene named 'gamma'"):
        main(["ir", f"{scene_file}::gamma"])


def test_a_file_with_no_scenes_fails_clearly(tmp_path):
    clear_registry()
    empty = tmp_path / "empty.py"
    empty.write_text("x = 1\n")
    with pytest.raises(SystemExit, match="defines no @scene"):
        main(["ir", str(empty)])
