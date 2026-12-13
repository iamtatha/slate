"""``slate`` command line interface."""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

from ..dsl import SceneDef, registered_scenes

QUALITY_SIZES = {
    "low": (854, 480),
    "medium": (1280, 720),
    "high": (1920, 1080),
}


def load_scene_file(path: Path) -> None:
    """Import a Python file so its ``@scene`` decorators run."""
    if not path.exists():
        raise SystemExit(f"slate: no such file: {path}")
    spec = importlib.util.spec_from_file_location(f"_slate_scenes_{path.stem}", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"slate: cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    # The scene file may import helpers sitting beside it.
    sys.path.insert(0, str(path.parent.resolve()))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)


def parse_target(target: str) -> tuple[Path, str | None]:
    """Split ``scenes/talk.py::intro`` into a path and an optional scene name."""
    if "::" in target:
        raw, name = target.split("::", 1)
        return Path(raw), name or None
    return Path(target), None


def resolve_scenes(target: str, explicit: str | None) -> list[SceneDef]:
    path, inline_name = parse_target(target)
    load_scene_file(path)
    scenes = registered_scenes()
    if not scenes:
        raise SystemExit(f"slate: {path} defines no @scene functions")

    wanted = explicit or inline_name
    if wanted is None:
        return list(scenes.values())
    if wanted not in scenes:
        known = ", ".join(sorted(scenes))
        raise SystemExit(f"slate: no scene named {wanted!r} in {path} (found: {known})")
    return [scenes[wanted]]


def cmd_render(args: argparse.Namespace) -> int:
    from ..pipeline import render

    size = QUALITY_SIZES[args.quality] if args.quality else None
    out_dir = Path(args.output) if args.output else Path("out")

    # Only redraw a progress line on a terminal; piped output gets one line per scene
    # rather than one per frame.
    tty = sys.stdout.isatty()

    for defn in resolve_scenes(args.target, args.scene):
        ir = defn.build(size=size)
        if args.fps:
            ir.fps = args.fps
        dest = out_dir / f"{defn.name}.mp4" if out_dir.suffix == "" else out_dir

        total = ir.frame_count
        print(f"slate: rendering {defn.name} — {ir.size[0]}x{ir.size[1]}, "
              f"{ir.duration:.2f}s, {total} frames")

        progress = _progress_printer(total) if tty else None
        render(ir, dest, on_frame=progress)
        print(("\r  " if tty else "  ") + f"wrote {dest}" + (" " * 24 if tty else ""))
    return 0


def _progress_printer(total: int):
    def progress(done: int, count: int = total) -> None:
        print(f"\r  {done}/{count} frames ({100 * done / count:.0f}%)", end="", flush=True)

    return progress


def cmd_scenes(args: argparse.Namespace) -> int:
    path, _ = parse_target(args.target)
    load_scene_file(path)
    scenes = registered_scenes()
    if not scenes:
        print(f"no scenes in {path}")
        return 1
    for defn in scenes.values():
        ir = defn.build()
        print(
            f"{defn.name:24} {ir.size[0]}x{ir.size[1]}  {ir.fps}fps  "
            f"{ir.duration:6.2f}s  {len(ir.beats)} beats  {len(ir.order)} nodes"
        )
    return 0


def cmd_ir(args: argparse.Namespace) -> int:
    for defn in resolve_scenes(args.target, args.scene):
        print(defn.build().to_json())
    return 0


def cmd_still(args: argparse.Namespace) -> int:
    from ..media.encode import write_png
    from ..pipeline import render_frame_at

    out_dir = Path(args.output) if args.output else Path("out")
    for defn in resolve_scenes(args.target, args.scene):
        ir = defn.build()
        frame = render_frame_at(ir, args.at)
        dest = out_dir / f"{defn.name}-{args.at:g}s.png"
        write_png(dest, frame)
        print(f"slate: wrote {dest}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="slate", description="Make technical explainer videos in Python."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def add_target(p: argparse.ArgumentParser) -> None:
        p.add_argument("target", help="scene file, optionally FILE.py::scene_name")
        p.add_argument("scene", nargs="?", default=None, help="scene name")

    render_p = sub.add_parser("render", help="render scenes to video")
    add_target(render_p)
    render_p.add_argument("-o", "--output", default=None, help="output file or directory")
    render_p.add_argument("-q", "--quality", choices=sorted(QUALITY_SIZES), default=None)
    render_p.add_argument("--fps", type=int, default=None)
    render_p.set_defaults(func=cmd_render)

    still_p = sub.add_parser("still", help="render one frame to PNG")
    add_target(still_p)
    still_p.add_argument("--at", type=float, default=0.0, help="time in seconds")
    still_p.add_argument("-o", "--output", default=None)
    still_p.set_defaults(func=cmd_still)

    scenes_p = sub.add_parser("scenes", help="list scenes in a file")
    scenes_p.add_argument("target")
    scenes_p.set_defaults(func=cmd_scenes)

    ir_p = sub.add_parser("ir", help="print a scene's IR as JSON")
    add_target(ir_p)
    ir_p.set_defaults(func=cmd_ir)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args) or 0)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
