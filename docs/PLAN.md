# Slate — Design & Implementation Plan

> A Python library for making technical explainer videos. Like Manim, but you can
> actually get a good-looking video out of it in ten minutes.

**Status:** planning · **Last updated:** 2026-12-13

---

## 1. Why

Manim is extraordinary, and expensive to author in. The specific pains, verified against
Manim CE 0.22.1 (2026-12-13):

| Pain | What it costs you |
|---|---|
| Manual positioning (`.next_to()`, `.shift()`, `arrange()`, `VGroup`) | The single biggest time sink; positions compute once, so every content tweak cascades |
| Explicit play calls (`self.play(Transform(a, b))`) | You describe *how* to animate, not *what* changes |
| No re-render on save, no timeline scrubbing | Edit → render → watch → repeat |
| System build deps on macOS and Linux (cairo, pango, a C compiler) | Install friction before frame one, and breakage on upgrades |
| Hundreds of `Mobject` classes, several ways to do everything | Long ramp-up; answers rot across 3b1b/CE versions |
| Defaults look like defaults | Every video needs styling work to not look like homework |

**What is *not* on this list, having been checked:** Manim needs no system ffmpeg (it
bundles the libraries via PyAV), LaTeX is optional (and `manim[typst]` gives typeset math
with no system install), it caches rendered animation segments, and it has had GPU
rendering and 3D for years. [FEATURES.md §11](FEATURES.md) keeps the full
verified ledger of what Manim already does — read it before repeating any comparison
claim publicly.

None of the remaining pains are essential to the problem of "animate an explanation".
They're accidents of a tool that grew out of one person's video pipeline.

**Slate's thesis:** the hard parts of animation (layout, timing, transitions) can be
*inferred* from a declarative description of scene state. You say what's on screen and
what changes; the library figures out the motion.

### What Slate is not

Three different kinds of "no" tend to get flattened into the word *non-goal*. Separated
here, because only one of them is an actual architectural ceiling — the rest are
promises we decline to make, not things the library is incapable of.

#### Scope discipline — achievable, but not what the API optimizes for

**General motion graphics / programmatic After Effects.** Slate will have paths,
transforms, masks, clipping, blend modes, runtime shaders, easing and timelines — Skia
hands most of that over for free, so motion-graphics-shaped work is largely *achievable*.
What's excluded is designing *around* AE's model (layer stack → effects chain → keyframe
curves) instead of ours (content → state). Adopting the layer/keyframe mental model
would cost the state-diff simplicity in §3, which is the entire reason to build this.
An effects stack (blur/glow/displace per node) is cheap to bolt on later through Skia's
image filters; it's the layer-centric *API* we don't want.
→ *Cost to relax: medium, and mostly a question of taste.*

**Manim API compatibility.** `from manim import *` will never work, deliberately.
Manim's API is the problem being solved; supporting it means supporting explicit
`Transform` objects and the `Mobject` hierarchy, which are structurally incompatible
with state-diff animation. *Interop*, though, is cheap and worth having: SVG in and out,
a Manim-rendered clip usable as an `s.video(...)` node, and possibly a small
`slate.compat` module mapping the twenty most common Manim idioms onto Slate names,
purely to shorten the ramp for people arriving from Manim.
→ *Cost to relax: trivial for interop, prohibitive and self-defeating for parity.*

#### Product boundary — a gradient, not a wall

**GUI editor.** "Code is the source of truth" does not mean "no GUI" — the phase-2
preview player *is* one. The actual gradient:

1. **Inspect** — scrub the timeline, browse the node tree, toggle layout-box overlays.
   *Planned, phase 2.*
2. **Nudge and emit** — drag a node in the preview and have Slate write the resulting
   `at(x, y)` or `gap=` change back into your source as a patch. Feasible as long as the
   builder records source locations alongside nodes, which it should do anyway for error
   messages. *Plausible at phase 5+, and genuinely nice to have.*
3. **Round-trip editor** — the GUI owns the file and code becomes generated output.
   *This* is the non-goal: it fights Python-as-source, code review, and version control.

#### Deferred by architecture — native 3D

3D *is* a confirmed requirement (see **D5**). What's permanently excluded is **3D in the
main scene graph** — giving every node a z coordinate and making the 2D renderer
depth-aware.

That version infects every layer above the rasterizer: projection and depth sorting in
the renderer, mesh and material types in the IR, quaternion interpolation in the diff
planner, and layout verbs (`below=`, `beside=`) that stop meaning anything. You'd pay
that complexity on all scenes, including the ~95% that are text, diagrams and equations.

The supported version is an **embedded 3D viewport node** (D5): 3D renders through its
own pipeline and composites into the 2D scene as a textured rectangle. 3D becomes a
*node type*, not a property of the universe.
→ *Native: don't. Viewport: planned — §4 reserves the seams, phase 6 builds it.*

---

## 2. Primary decisions

These are decided *for now* and deliberately revisitable. Each records what would make
us change our mind.

### D1 — Authoring: Python-first, with an IR that makes YAML a free add-on later

**Decision:** The primary authoring surface is a slim Python API. Every scene compiles
to a serializable **Scene IR**. A YAML/TOML front end is built later as a thin loader
over that same IR, not as a parallel system.

**Rationale** (this was the open question — here's the reasoning in full):

You asked for complete flexibility *and* maximum speed, and noted YAML seems to serve
speed. I think that trade-off is mostly an illusion created by Manim's API, not by
Python:

1. **Good Python is already as terse as YAML.** The verbosity people blame on Manim
   being "code" is actually explicit transition objects, manual coordinates, and
   `VGroup` wrangling. Fix those three and the line count collapses. Compare — same
   scene, both surfaces:

   ```yaml
   # YAML
   - title: Pythagorean theorem
   - draw: triangle
     sides: [3, 4, 5]
     label: [a, b, c]
   - beat: 1.5s
   ```
   ```python
   # Python
   s.title("Pythagorean theorem")
   tri = s.triangle(3, 4, 5, label=["a", "b", "c"])
   s.beat(1.5)
   ```

   The Python is *shorter*, and `tri` is a handle you can reference later without
   inventing `$triangle.hypotenuse` selector syntax.

2. **YAML cannot do the complex things you asked for.** No loops, conditionals,
   variables, functions, or data-driven scenes. Every config language that gets used
   for real work eventually grows a bad programming language inside it — see GitHub
   Actions expressions, Ansible's `when:`, Helm templates. If YAML is the primary
   surface, that's the destination.

3. **Tooling is free in Python, absent in YAML.** Autocomplete, type checking,
   go-to-definition, rename-refactor, debugger breakpoints inside a scene, pytest.

4. **But build the IR anyway.** If every scene reduces to a JSON-serializable graph,
   then: the YAML front end is ~200 lines whenever you want it; LLM generation targets
   a stable documented schema instead of freeform code; the frame cache gets
   content-addressed hashes; and a future web renderer gets a wire format for free.

So the shape is **one core, optional surfaces** — and the order matters: Python API and
IR first, extra front ends once the IR has stopped moving.

*Revisit if:* real usage shows most scenes are static content with no logic, or
non-programmers become a target audience.

### D2 — Renderer: own renderer on Skia, ffmpeg for encode

**Decision:** Build the renderer. Skia via `skia-python` for rasterization,
`imageio-ffmpeg` (bundles a static ffmpeg binary) for encoding. No Manim dependency, no
system ffmpeg, no LaTeX.

Verified available (2026-12-13): `skia-python` 144.1 ships wheels for macOS arm64 +
x86_64, manylinux aarch64 + x86_64, and Windows, for CPython 3.9–3.15. `pip install`
genuinely just works on every platform we care about.

The install win here is narrower than it first looks and worth stating precisely: Manim
*also* needs no system ffmpeg (PyAV bundles it) and *can* do math with no TeX install
(`manim[typst]`). The remaining difference is build dependencies — Manim's pycairo and
ManimPango compile from source, so macOS needs `brew install cairo pkg-config` and Linux
needs a C compiler plus Pango/Cairo headers. Skia's wheels need none of that. Real, but
it's "no compiler" rather than "no ffmpeg".

Why Skia over Cairo: GPU surface support when we want it, far better text handling,
modern blend modes and effects, runtime shaders. Cairo's advantages (smaller, simpler)
don't outweigh weaker typography for a text-heavy use case.

The renderer sits behind a narrow `Backend` protocol (≈12 drawing primitives), so a
Cairo or browser backend can slot in later without touching the DSL or IR.

*Revisit if:* Skia's Python bindings stall on new CPython releases, or we want the
interactive-web-player story badly enough to go browser-first.

### D3 — Scope: general technical explainers

Math, diagrams, code, data viz, and slide-like sequences. Broad enough for most
educational and developer content; narrow enough to stay opinionated. Concretely, the
test is: *could you make a good conference talk or a YouTube explainer with this?* If
yes, in scope. If it's a title sequence or a product promo, out.

### D4 — Name: **Slate**

A chalkboard you explain on, and the film slate that starts a take. Short, verb-friendly
("slate a scene"), `import slate`.

- **PyPI:** `slate` is taken by an abandoned PDF extractor (v0.5.2). Plan: distribute as
  **`slate-video`**, import as `slate`. `slate-py` and `slatekit` are also free. A
  PEP 541 reclaim request for the abandoned name is worth filing in parallel — low odds,
  zero cost.
- **GitHub:** `<your-account>/slate`.
- Runners-up, kept on record: **Choreo** (PyPI taken), **Animato** (PyPI free),
  **Flipbook** (PyPI taken).

### D5 — 3D: confirmed requirement, delivered as an embedded viewport node

**Decision:** 3D ships (phase 6), as a **viewport node** — `s.scene3d(...)` renders
through its own GPU pipeline (`moderngl` 5.13, wheels verified for macOS arm64, Linux,
Windows) and composites into the 2D scene as a textured rectangle. Native 3D in the main
scene graph is permanently out (§1).

Why not native, given we know 3D is coming: in a technical explainer, 3D content is
almost always a *panel in a composition* — a rotating surface beside an equation, an
orbiting camera over a mesh with labelled axes — not a world that the title text lives
inside. A viewport buys ~95% of the value for ~15% of the complexity, keeps 3D an
optional dependency (`pip install slate-video[3d]`), and keeps the 2D core's layout,
diffing and caching untouched.

**What a viewport cannot do:** depth-interleave 2D and 3D. A text label cannot sit
*behind* a sphere. Mitigated by seam 7 below, which covers the real need (labelled axes,
annotated points) by projecting 3D positions out to 2D anchors.

**Seams to reserve in phases 0–1.** This is the actual cost of the decision, and it's why
it has to be made now — each item is free or near-free today and expensive to retrofit:

1. **4×4 transforms everywhere.** Use `SkM44`-style 4×4 matrices as the transform
   representation from the first commit, not 2×3 affine. Also what 2.5D perspective needs.
2. **`draw_image(surface, dst, transform)` in the `Backend` protocol.** Required for
   `s.image(...)` regardless; the 3D viewport composites through this exact call.
3. **Open node-type registry, not a closed enum.** Adding `Scene3D` must not require an
   IR major-version bump. Node types are registered strings with a schema.
4. **Type-keyed interpolator registry.** Quaternion/rotation interpolation later becomes
   a registration, not an edit to a `match` statement in the diff planner.
5. **Explicit camera → projection stage** between layout and raster, rather than pixel
   math scattered through drawing code. This is the seam a 3D camera slots into.
6. **Optional-extra + entry-point plugin loading.** `slate[3d]` must be installable
   without the base package importing anything 3D. Needed for the plugin API anyway (D7).
7. **Viewports expose their camera.** `vp.project(point3d) -> anchor` returns a 2D layout
   anchor, so ordinary `s.text(..., at=vp.project(p))` labels track 3D geometry.
8. **Don't assume CPU raster.** `skia-python` exposes GPU contexts (`GrDirectContext`);
   with a GPU-backed surface, the viewport renders into a texture Skia samples directly
   with no CPU readback. Keep that path open — don't bake `bytes`-in-memory assumptions
   into the backend protocol.

*Revisit if:* real scenes turn out to want genuine depth interleaving of text and
geometry, which would mean the viewport framing was wrong about how 3D gets used.

### D6 — `beat()` semantics: transition duration positional, hold separate, narration wins

This had to be unambiguous before anyone writes a scene, so:

```python
s.beat()              # theme-default transition, theme-default hold
s.beat(0.8)           # 0.8s transition, theme-default hold
s.beat(0.8, hold=2.0) # 0.8s transition, then sit for 2s
s.wait(2.0)           # pure hold, commits nothing
```

- **`beat(duration)`** — *how fast things change.* Commits pending mutations and animates
  the diff over `duration`.
- **`hold`** — *how long it then sits still.* Defaults from the theme so that a bare
  `beat()` produces watchable pacing instead of a strobe.
- **Narration overrides hold.** If the beat is preceded by `s.say(...)`, the hold becomes
  the length of that narration line. Narration owns pacing; `beat` only owns motion speed.
- **`beat()` with nothing pending is a pure hold** — so it reads as "pause here", matching
  what people will assume.

### D7 — One node contract; no privileged built-in nodes

**Decision:** built-in nodes are implemented through the same public contract third-party
nodes use, from day one:

```python
measure(constraints) -> Size      # layout pass 1
arrange(box) -> list[ChildBox]    # layout pass 2
draw(backend, ctx) -> None        # raster
diff(previous) -> list[Delta]     # state-diff planning
```

Dogfooding this is the only reliable way to keep the plugin API honest — the phase-3
widgets (code blocks, plots, diagrams) become the proof, and the 3D viewport (D5) is
just another node implementing it. Registration via entry points, resolving the
"plugin API shape" question early because D5's seam 6 needs it anyway.

### D8 — No silent network calls; `say()` works with zero audio

**Decision:** the library never makes a network request unless explicitly configured to.
There is no default TTS provider.

`s.say("...")` with no TTS configured still does useful work: it emits subtitles and
derives beat pacing from an estimated reading rate (words per minute). So scenes are
watchable, correctly paced and captioned offline, with no account and no API key. Wiring
a provider — or supplying your own recorded WAV — is an explicit opt-in.

Scenes are also, as a consequence, reproducible in CI without credentials, which is what
makes the phase-3 snapshot tests (§6.9) viable.

### D9 — Scene discovery: `@scene` registry, not module scanning

Explicit registration. Helper functions can live beside scenes without being mistaken for
them, the decorator is a natural home for per-scene metadata (`@scene(aspect="9:16")`),
and `slate render scenes/talk.py::intro` addressing follows directly.

---

## 3. The core idea: state-diff animation

This is the one mechanism that makes everything else simpler, so it's worth stating
precisely.

Manim model — you name the transition:

```python
self.play(Transform(eq1, eq2), eq1.animate.set_color(YELLOW), run_time=0.8)
```

Slate model — you mutate state; `beat()` commits the diff as an animation:

```python
eq.text = "3^2 + 4^2 = 5^2"      # recorded, not applied
tri.side("c").color = "accent"   # recorded, not applied
s.beat(0.8)                      # diff both against previous state, animate, then hold
```

Mechanically: the scene graph has a current state. Mutations are buffered. On `beat()`,
the engine diffs buffered state against committed state and plans a transition per
changed property — position/size changes become eased moves, color changes become
cross-fades, text changes become morphs or type-ons, added nodes fade/draw in, removed
nodes fade out. Then it commits.

**The rule that makes this work** (learned the hard way in phase 0 — the first
implementation got it wrong and animated nothing):

| Operation | Goes to | Effect |
|---|---|---|
| **Creating** a node | committed state, immediately | Created before the first `beat()`, it is simply there at t=0. Created after one, it is absent from the captured snapshot, so the planner sees it appearing and fades it in. |
| **Mutating** a property | pending, always | Commits on the next `beat()`, which animates the difference. |

The tempting alternative — "everything before the first `beat()` is the opening state"
— is wrong, because the most common shape in a scene is *construct, mutate, beat*, and
that rule folds the mutation into the opening state so the beat has nothing left to
animate. Creation and mutation have to be treated differently, not early and late.

A property set for the first time mid-scene also needs a value to animate *from*, so
snapshots are filled with each node type's declared defaults at build time. Setting
`box.scale = 0.4` at beat 2 then eases from 1.0 instead of snapping.

This is the Keynote "Magic Move" / `reveal.js` auto-animate model applied to a
programmatic API. It is why the Python surface *feels* declarative while remaining
ordinary Python — you can put mutations inside a `for` loop and get a sequence of
animations for free.

**The hard requirement it creates:** stable node identity across states. Nodes get
implicit keys from creation order and type, overridable via `key=`. Diffing ambiguity
(two identical circles swapping places) resolves by key, and the engine warns when it
has to guess. This is the main correctness risk in the design — see §9.

---

## 4. Architecture

```
  front ends           core                                         output
  ─────────────   ──────────────────────────────────────────   ─────────────────
  Python DSL ─┐
              │   Scene IR ─▶ Layout ─▶ Timeline ─▶ Project ─▶ Raster ─▶ Encode
  YAML spec ──┼─▶  (JSON)     solver    planner     camera      (Skia)    (ffmpeg)
  (phase 7)   │   nodes +   constraints  state     → screen        ▲         │
              │    state    → geometry   diffs       space         │     audio mix
  slate gen ──┘                        → keyframes                 │    (narration)
  (phase 7)                                                        │
                    3D viewport ──▶ GPU texture ───────────────────┘
                 (moderngl · optional extra · phase 6)
```

The **Project** stage exists from phase 0 even though 2D needs almost nothing from it —
it's D5's seam 5, the single place that owns camera → screen-space conversion. Without
it, pixel math scatters through the draw code and a 3D camera has nowhere to live.

### Module layout

| Module | Responsibility |
|---|---|
| `slate/dsl/` | Authoring API. Builder objects that emit IR. The only public surface. |
| `slate/ir/` | Dataclasses, JSON schema, version tag, (de)serialization. The contract. |
| `slate/layout/` | Flow + constraint solver: declarative layout → absolute geometry. |
| `slate/anim/` | Easing, interpolators, the state-diff planner, timeline sampling. |
| `slate/render/` | `Backend` protocol + `skia.py`. Scene graph → pixels. |
| `slate/text/` | Font resolution, shaping, math typesetting. |
| `slate/media/` | Encoding, audio mixing, TTS adapters, subtitle export. |
| `slate/widgets/` | Composite content: code blocks, plots, tables, diagrams. |
| `slate/preview/` | Dev server, file watcher, scrubbable player. |
| `slate/cli/` | `slate render | watch | init | gen`. |
| `slate/three/` | *(phase 6, optional extra)* 3D viewport node — mesh, camera, moderngl pipeline. Imports `ir` and `render`; nothing imports it. |

Dependency rule: `dsl → ir ← {layout, anim, render}`. The IR knows nothing about the
DSL; the renderer knows nothing about authoring; `three` is a leaf nobody depends on.
Enforced by an import-linter check in CI, because this is exactly the boundary that rots
first — and because D5 only works if the base package can't accidentally import 3D.

### Pipeline stages

1. **Build** — run the user's scene function; collect nodes, state snapshots, cues. No
   rendering, no layout. Output: IR.
2. **Layout** — solve each state snapshot to absolute geometry. Pure function of
   (IR state, frame size, theme).
3. **Plan** — diff consecutive snapshots into keyframe tracks with easing.
4. **Sample** — for frame *n*, interpolate tracks → a flat draw list.
5. **Project** — apply the camera: scene space → screen space, via 4×4 matrices.
6. **Raster** — draw list → `Backend` calls → RGBA buffer.
7. **Encode** — buffers + audio → mp4/webm/gif/png-sequence.

Stages 2–6 are pure and cacheable. That's what makes hot reload and incremental
rendering tractable rather than aspirational.

---

## 5. API sketch

Illustrative, not final. The constraint is **~15 core verbs** — if a thirteenth way to
put a rectangle on screen is needed, something upstream is wrong.

```python
from slate import scene, Scene

@scene
def pythagoras(s: Scene):
    with s.column(gap=48):                              # auto-layout; no coordinates
        s.title("The Pythagorean theorem")
        tri = s.triangle(3, 4, 5, label=["a", "b", "c"])
        eq  = s.math("a^2 + b^2 = c^2")

    s.say("A right triangle has one square corner.")     # narration + subtitle + timing
    s.beat()

    s.focus(tri.side("c"))                               # dims everything else
    s.say("The longest side is called the hypotenuse.")

    eq.text = "3^2 + 4^2 = 5^2"                          # state-diff animation
    tri.side("c").color = "accent"
    s.beat(0.8)

    for i, step in enumerate(["9 + 16 = 25", "25 = 25"]):
        eq.text = step
        s.beat(0.6)
```

```bash
slate watch scenes/pythagoras.py      # live preview, re-renders on save
slate render scenes/ -o out/ --quality high --aspect 16:9,9:16
```

### Core verbs

- **Content:** `text` `title` `math` `code` `image` `svg` `plot` `table` `diagram`
- **Shapes:** `shape(...)` with `rect|circle|line|arrow|polygon|triangle` + `path`
- **Grouping / layout:** `row` `column` `stack` `grid` `overlay` (context managers)
- **Time:** `beat` `say` `wait` `together`
- **Emphasis:** `focus` `show` `hide`
- **Camera:** `camera.to(node)` `camera.zoom(...)`

### Layout

Declarative first: containers (`row`/`column`/`grid`/`stack`) with `gap`, `align`,
`pad`, plus relational placement (`below=`, `beside=`, `inside=`). Escape hatch:
`at(x, y)` and explicit `anchor=`, available everywhere but never required.

The payoff is §6's responsive export: because layout is solved from constraints rather
than baked coordinates, the same scene can re-solve for 9:16 instead of being re-authored.

### Theme

One `Theme` object: palette (semantic names — `fg`, `muted`, `accent`, `ok`, `warn`,
plus a validated categorical series), type scale, spacing scale, easing defaults. Ships
light and dark, both checked for contrast. Nothing in the API takes a raw hex code
unless you insist; `color="accent"` resolves through the theme. **Default output should
look deliberate with zero styling input** — this is a feature, not polish to add later.

---

## 6. Differentiating features

Beyond "Manim but simpler". Roughly in order of how much they'd matter to an author.
[FEATURES.md §11](FEATURES.md) is the verified ledger of which of these Manim already has
— several of them it does.

1. **Live preview with hot reload** — `slate watch` opens a scrubbable player that
   re-renders on save, seeking to the beat you last touched. Manim has an interactive
   live-preview window (`-l`, `--enable_gui`); what it has no documented support for is
   re-rendering on file save or seeking a timeline.
2. **Incremental rendering** — content-addressed cache keyed on (node state, theme,
   frame size, renderer version). Editing beat 9 of 12 re-renders beat 9 only. *Manim
   caches animation segments too; the difference is granularity and that ours feeds the
   live preview.*
3. **State-diff animation** (§3) — no play calls to write. Manim's `.animate` is the
   closest equivalent and still requires wrapping each change in `self.play(...)`.
4. **Auto-layout** — no coordinate arithmetic, and layout re-solves when content changes
   rather than being computed once at `arrange()` time.
5. **Narration-driven timing** — write `s.say(...)`, get TTS (pluggable; also accepts a
   recorded WAV), animations aligned to word timings from forced alignment, and
   SRT/VTT subtitles generated from the same text. Narration and animation stay in one
   file instead of being reconciled in an editor. *Manim covers this with the third-party
   `manim-voiceover` plugin; the difference is that narration owns beat pacing in the
   core timing model, and that it degrades to captions + estimated pacing with no
   provider configured (D8).*
6. **Responsive export** — author once, export 16:9 + 9:16 + 1:1. Layout re-solves per
   aspect; nodes can declare `hide_on="portrait"` for the rare case that needs it.
7. **No build dependencies** — `pip install slate-video` and nothing else: no compiler,
   no Cairo or Pango headers, no TeX. Skia ships wheels; see D2 for how this differs from
   Manim's situation (narrower than it sounds, but real).
8. **An assembled explainer toolkit** — code with reveal/diff/trace and terminal
   sessions; charts with legends and animated dataset transitions; architecture, sequence
   and state diagrams with routed edges; derivation chains. Catalogued in
   [FEATURES.md §10](FEATURES.md). *Manim has primitives in all five content areas and
   ships almost none of the assembled widgets — this is probably the most visible
   difference of the lot, and the one D3's scope is really about.*
9. **Snapshot testing** — deterministic rendering + per-frame perceptual hashes, so a
   library of scenes is regression-testable in CI.
10. **Multi-format export** — mp4, webm, gif, png sequence, and a slide deck (PDF/HTML
    where each `beat()` is a slide break) from the same scene. *Manim exports all the
    video formats already; only the slide-deck target and the multi-aspect pass (#6) are
    actually new.*
11. **Agent-friendly surface** — small stable API, documented IR schema, and
    `slate gen "..."` that emits editable scene code. Deliberately a front end over the
    real library, never a replacement for it.

---

## 7. Math without LaTeX

Math typesetting is the one content type that can drag a system dependency into an
otherwise pip-only install, so it deserves its own plan. (Manim reached the same
conclusion from the other direction: LaTeX is optional there, with `manim[typst]` as the
bundled-compiler alternative.)

- **Default:** `ziamath` (v0.13, verified on PyPI) — renders LaTeX math and MathML to
  SVG paths in pure Python using real OpenType MATH-table fonts (STIX Two Math). No TeX
  install. Covers the overwhelming majority of what explainer videos need.
- **Fallback:** `matplotlib`'s `mathtext` — pure Python, different TeX subset, useful as
  a cross-check.
- **Opt-in escape hatch:** real LaTeX backend (`latex` + `dvisvgm`) for authors who need
  `tikz`, exotic packages, or exact journal typesetting. Opt-in, never required.

The SVG path output feeds the same path-rendering code as everything else, which means
math glyphs participate in state-diff animation (term-by-term morphing) rather than
being opaque bitmaps.

---

## 8. Roadmap

Each phase ends with something runnable. No phase is allowed to be pure refactoring.

| Phase | Goal | Done when |
|---|---|---|
| **0 — Skeleton** ✅ | Repo, packaging, CI, IR v0, Skia surface, ffmpeg export, **D5 seams 1–6** | ~~A 5-second scene renders from ~10 lines of Python~~ — done, see `examples/hello.py` |
| **1 — Core** | Layout solver, core verbs, state-diff animation, theme, node contract (D7) | A static-content explainer with 6 beats looks good with zero styling |
| **2 — DX** | `slate watch` hot reload, frame cache, error messages that point at the scene line | Edit-to-preview under 1s for a typical scene |
| **3 — Content** | Code blocks, plots, tables, diagrams, math (§7) | A code-walkthrough video and a math video, end to end |
| **4 — Voice** | `say()`, TTS adapters, forced alignment, subtitles, audio mix | A narrated 2-minute video with synced subtitles, one file |
| **5 — Reach** | Responsive multi-aspect export, slide/PDF export, gif/webm | One scene → landscape video + vertical short + slide deck |
| **6 — 3D** | `s.scene3d(...)` viewport node, moderngl pipeline, camera, projection anchors (seam 7) | A rotating surface plot with labelled axes, composited beside 2D content |
| **7 — Surfaces** | YAML front end, `slate gen`, documented plugin API | A scene authored in YAML and one generated from a prompt both render |
| **8 — Launch** | Docs site, example gallery, tutorial, v1.0 on PyPI | A stranger ships a video without reading source |

**Phase 0 is the real milestone.** Everything after it is addition; getting pixels from
Python through Skia into an mp4 on three platforms is where the unknowns live.

**3D sits at phase 6, ahead of Surfaces and Launch, on purpose.** Not because it's more
valuable than a YAML front end, but because it's the one phase that can invalidate an
earlier decision. If the viewport framing turns out to be wrong (D5's revisit condition),
we need to know *before* v1.0 freezes the IR and the node contract — a YAML loader and a
docs site can be added after 1.0 without breaking anyone; a reworked node model cannot.

### Success criteria

- **Install to first rendered video: under 2 minutes**, one `pip install`, no system packages.
- A representative Manim scene reproduced in **≤50% the lines**, no coordinate math.
- Preview feedback loop **under 1 second** for a typical scene.
- Default-themed output that a reasonable person would publish **without styling it**.

---

## 9. Risks

| Risk | Severity | Mitigation |
|---|---|---|
| **State-diff identity ambiguity** — engine can't tell which node became which | High | Implicit keys from creation order + type; explicit `key=` override; warn loudly when guessing; make `s.morph(a, b)` available for manual control |
| **Math quality without LaTeX** | High | `ziamath` + STIX Two covers most cases; keep the real-LaTeX backend as opt-in, don't pretend it's never needed |
| **Scope creep into motion graphics** | High | Hard cap on core verb count; everything else is a widget or a plugin. The test is §1's scope discipline — does this verb serve "content + state", or does it drag us toward "layers + keyframes"? |
| **Layout solver complexity** | Medium | Start with flow layout only (row/column/grid). Add constraints *only* when a real scene needs them |
| **Render performance** | Medium | Frame cache from phase 2; parallel render by beat; Skia GPU surface if CPU raster stalls |
| **Text shaping / non-Latin scripts** | Medium | Use Skia's shaper (HarfBuzz-backed) rather than hand-rolling; test CJK + RTL early, not at the end |
| **Viewport framing for 3D is wrong** — real scenes want text depth-interleaved with geometry | Medium | Projection anchors (D5 seam 7) cover labelled axes and annotated points, which is the bulk of the need. Phase 6 lands before v1.0 specifically so this can still be answered |
| **Headless GPU in CI** — moderngl needs a GL context; CI runners often have none | Medium | EGL/osmesa software context for CI; 3D snapshot tests tolerate a looser perceptual threshold than 2D; `slate[3d]` tests skip cleanly when no context is available |
| **`skia-python` bind lag on new CPython** | Low | `Backend` protocol keeps Cairo as a fallback; currently ships wheels through 3.15 |
| **Audio/video sync drift** | Low | Fixed frame rate, sample-accurate audio placement, integer frame math everywhere |

---

## 10. Open questions

The phase-0-blocking questions are now resolved as D5–D9. What remains is genuinely
deferrable — none of it constrains the IR or the node contract.

- **Interactive web player** — the IR makes it possible (D2's browser backend). Is
  "embeddable interactive explainer" a product or a distraction? *Not pursued; the door
  stays open for free because stages 2–6 are pure and the IR serializes. Decide at phase 7.*
- **Which TTS provider gets first-class adapter support** — D8 settles that there's no
  default and no silent network call; it doesn't settle which two or three providers ship
  as built-in adapters. *Decide at phase 4, from whatever has the best word-timing output.*
- **Constraint solving beyond flow layout** — row/column/grid covers the common cases. If
  scenes start needing real constraints (Cassowary-style), that's a solver dependency and
  a layout-IR change. *Decide when a real scene forces it, not before.*
- **Mesh sources for 3D** — procedural only (parametric surfaces, primitives), or import
  OBJ/glTF? Procedural covers math content; import serves everything else. *Decide at
  phase 6; it's additive either way.*
- **Caching across machines** — the frame cache is content-addressed, so a shared remote
  cache is possible. Useful for teams, irrelevant for one author. *Not before 1.0.*

---

## 11. Decisions log

| Date | Decision | Notes |
|---|---|---|
| 2026-12-13 | Name: **Slate**; PyPI `slate-video`, import `slate` | `slate` taken by abandoned pkg; reclaim request optional |
| 2026-12-13 | Own renderer (Skia + ffmpeg), no Manim dependency | Explicitly marked revisitable; web backend kept viable |
| 2026-12-13 | Scope: general technical explainers | Math + diagrams + code + data viz |
| 2026-12-13 | Python-first authoring, IR-backed; YAML deferred to phase 7 | See D1 for the full argument |
| 2026-12-13 | State-diff animation as the core model | Accepts identity-ambiguity risk in exchange for API simplicity |
| 2026-12-13 | Non-goals split into scope discipline / product boundary / architectural ceiling | Only native-3D-in-scene-graph is a real ceiling; motion graphics, GUI and Manim interop are relaxable — see §1 |
| 2026-12-13 | **D5** — 3D confirmed as a requirement; delivered as an embedded viewport node at phase 6, with 8 seams reserved in phases 0–1 | Native 3D in the main scene graph stays permanently out. Seams are the real cost and must land before any scene is written |
| 2026-12-13 | **D6** — `beat(duration)` = transition; `hold=` separate; narration overrides hold | Unblocks writing scenes at all |
| 2026-12-13 | **D7** — built-in nodes use the public node contract; no privileged internals | Resolves "plugin API shape" early; D5 seam 6 required it anyway |
| 2026-12-13 | **D8** — no silent network calls; no default TTS; `say()` works fully offline | Makes CI snapshot tests viable without credentials |
| 2026-12-13 | **D9** — `@scene` decorator registry for discovery | Explicit; carries per-scene metadata; enables `file.py::name` addressing |
| 2026-12-13 | Roadmap: 3D at phase 6, ahead of Surfaces and Launch | It's the only phase that can invalidate an earlier decision; must land before v1.0 freezes the IR |
| 2026-12-13 | **Phase 0 shipped.** Skia→ffmpeg pipeline, IR v0, node contract, state-diff planner, CLI, 87 tests, CI on 3 OSes | Seams 1–6 and 8 in place; seam 7 waits for the viewport. Known gap: no layout solver yet, so phase 0 is absolute positioning |
| 2026-12-13 | Creation commits immediately; mutation is always pending | The "everything before the first beat is opening state" rule broke *construct → mutate → beat*, the commonest shape in a scene. See §3 |
| 2026-12-13 | Snapshots are filled with node-type defaults at build time | A property first set mid-scene otherwise has no origin to animate from, and snaps. Keeps the IR self-describing for the phase-7 YAML front end |
| 2026-12-13 | Interpolation does not clamp `t` to [0, 1] | Overshooting easings (`out-back`) are supposed to pass the target and settle back; clamping silently flattened every one of them |
| 2026-12-13 | Comparison claims verified against Manim CE 0.22.1; four retracted | "Mandatory LaTeX", "needs system ffmpeg", "no caching", "no live preview" were all false or stale. Ledger in [FEATURES.md §11](FEATURES.md); re-verify before publishing any comparison |
