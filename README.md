# Slate

**Make technical explainer videos in Python. Say what changes; Slate works out the motion.**

> Pre-alpha — phase 0 of the [roadmap](docs/PLAN.md). The pipeline renders end to end,
> but the layout solver, theming and the widget library are not built yet.

```python
from slate import scene

@scene(size=(1280, 720))
def hello(s):
    s.title("hello from slate")
    dot = s.circle(r=56, fill="accent", x=200, y=420)
    box = s.rect(200, 200, stroke="warn", stroke_width=4, y=420)

    dot.x = s.width - 200          # mutate state...
    box.rotation = 0.785
    s.beat(2.0, hold=0.4)          # ...and the diff becomes the animation
```

```bash
pip install -e ".[dev]"
slate render examples/hello.py
```

## The idea

Most animation libraries make you name every transition. Slate diffs scene *state*: you
assign attributes, and `beat()` works out what changed and how to move it.

```python
eq.text = "3^2 + 4^2 = 5^2"      # recorded, not applied
dot.fill = "ok"                   # recorded, not applied
s.beat(0.8)                       # diff both, animate over 0.8s, then hold
```

`beat(duration)` is *how fast things change*. `hold=` is *how long they then sit still*.
From phase 4, narration set with `say()` owns the hold instead.

## Commands

| Command | Does |
|---|---|
| `slate render FILE.py [scene]` | Render to mp4 |
| `slate still FILE.py --at 2.5` | Render one frame to PNG |
| `slate scenes FILE.py` | List scenes with duration and beat count |
| `slate ir FILE.py` | Print the scene IR as JSON |

Scenes are addressable as `FILE.py::scene_name`.

## Docs

- [docs/PLAN.md](docs/PLAN.md) — architecture, decisions (D1–D9), roadmap, risks
- [docs/FEATURES.md](docs/FEATURES.md) — the feature catalogue, and a verified
  comparison with Manim

## Licence

MIT
