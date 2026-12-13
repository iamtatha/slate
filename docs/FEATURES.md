# Slate — Features

Companion to [PLAN.md](PLAN.md). That document argues *why*; this one enumerates *what*.

> **Nothing here is built yet.** Every entry carries the roadmap phase that delivers it.
> Treat this as a specification, not a changelog.

**Status legend:** `P0`–`P8` = roadmap phase from [PLAN.md §8](PLAN.md). `opt` = optional
extra, not in the base install.

---

## 1. Authoring

| Feature | Phase | Notes |
|---|---|---|
| Python-first API, ~15 core verbs | P1 | One obvious way per task; see [PLAN.md D1](PLAN.md) |
| `@scene` decorator registry | P0 | Carries per-scene metadata; `slate render file.py::name` addressing |
| Serializable Scene IR (JSON) | P0 | The contract every front end and renderer talks to |
| YAML / TOML front end | P7 | Thin loader over the same IR — not a parallel system |
| `slate gen "..."` → editable scene code | P7 | A front end over the real library, never a replacement |
| `slate init` project scaffold | P0 | |

## 2. Layout

Declarative, solved as a pass — not computed once at call time.

| Feature | Phase | Notes |
|---|---|---|
| Containers: `row` `column` `grid` `stack` `overlay` | P1 | Context managers with `gap`, `align`, `pad` |
| Relational placement: `below=` `beside=` `inside=` | P1 | |
| Absolute escape hatch: `at(x, y)`, `anchor=` | P1 | Available everywhere, required nowhere |
| Layout re-solves per state and per frame size | P1 | The property that makes §6 responsive export possible |
| Real constraint solving (Cassowary-style) | — | Deferred until a scene forces it ([PLAN.md §10](PLAN.md)) |

## 3. Animation

| Feature | Phase | Notes |
|---|---|---|
| State-diff animation | P1 | Mutate attributes; `beat()` diffs and plans the transition |
| `beat(duration, hold=)` | P1 | Transition vs. hold are separate; narration overrides hold ([D6](PLAN.md)) |
| Implicit transitions: move, resize, recolor, fade, draw-on, text morph | P1 | Inferred per changed property |
| Stable node identity + explicit `key=` | P1 | The correctness risk in state-diff; warns when it has to guess |
| Manual override: `s.morph(a, b)` | P1 | For when the diff planner guesses wrong |
| Easing library + theme-level defaults | P1 | |
| `s.together(...)` for concurrent changes | P1 | |
| Staggered reveals across a group | P1 | |

## 4. Content

| Feature | Phase | Notes |
|---|---|---|
| `text` `title` | P1 | Skia text shaping (HarfBuzz-backed) |
| Shapes: rect, circle, line, arrow, polygon, triangle, path | P1 | |
| `image` `svg` | P1 | SVG parsed to paths, so it participates in diffing |
| `math` — LaTeX subset, no TeX install | P3 | `ziamath` + STIX Two Math; real LaTeX as `opt` escape hatch |
| `code` — syntax highlighted, line-by-line reveal, diff animation | P3 | |
| `plot` — charts | P3 | |
| `table` | P3 | |
| `diagram` — boxes with routed edges | P3 | |
| Terminal session widget | P3 | |
| `scene3d(...)` — 3D viewport node | P6 `opt` | `moderngl` pipeline; composites as a texture ([D5](PLAN.md)) |
| `vp.project(point3d)` → 2D anchor | P6 `opt` | Lets ordinary 2D labels track 3D geometry |

## 5. Theming

| Feature | Phase | Notes |
|---|---|---|
| Single `Theme`: palette, type scale, spacing scale, easing defaults | P1 | |
| Semantic colors — `fg` `muted` `accent` `ok` `warn` + categorical series | P1 | `color="accent"`, not `color="#4C9AFF"` |
| Light and dark, both contrast-checked | P1 | |
| Zero-styling output that looks deliberate | P1 | Treated as a feature, not later polish |

## 6. Narration & captions

| Feature | Phase | Notes |
|---|---|---|
| `say("...")` as a core verb | P4 | Sets the beat's hold; narration owns pacing |
| Works fully offline with no TTS provider | P4 | Pacing from estimated reading rate ([D8](PLAN.md)) |
| No network call unless explicitly configured | P4 | No default provider, ever |
| Pluggable TTS adapters | P4 | |
| Bring-your-own recorded audio | P4 | |
| Forced alignment → word-level animation sync | P4 | |
| SRT / VTT caption export | P4 | Generated from the same text you wrote |

## 7. Preview & iteration

| Feature | Phase | Notes |
|---|---|---|
| `slate watch` — re-render on file save | P2 | Seeks to the beat you last edited |
| Scrubbable timeline | P2 | |
| Node-tree inspector, layout-box overlays | P2 | |
| Content-addressed frame cache | P2 | Keyed on node state, theme, frame size, renderer version |
| Errors that point at the scene line | P2 | Builder records source locations per node |
| Nudge-and-emit — drag in preview, patch your source | P5+ | Uses the same source-location records |
| Shared remote cache | — | Deferred; useful for teams, irrelevant for one author |

## 8. Output

| Feature | Phase | Notes |
|---|---|---|
| mp4, webm, gif, PNG sequence | P0 / P5 | mp4 at P0, rest at P5 |
| Responsive multi-aspect export — 16:9, 9:16, 1:1 | P5 | Layout re-solves per aspect; `hide_on="portrait"` for exceptions |
| Slide-deck export (PDF / HTML), each `beat()` a slide break | P5 | |
| Transparent background | P5 | |
| Deterministic rendering | P0 | Precondition for the next row |
| Per-frame perceptual-hash snapshot tests | P3 | Makes a scene library regression-testable in CI |

## 9. Extensibility

| Feature | Phase | Notes |
|---|---|---|
| Public node contract: `measure` / `arrange` / `draw` / `diff` | P1 | Built-ins use it too — no privileged internals ([D7](PLAN.md)) |
| Entry-point plugin registration | P0 | Required by D5's optional-extra mechanism anyway |
| `Backend` protocol (~12 primitives) | P0 | Keeps Cairo / browser backends viable |
| Documented IR schema | P0 | What makes YAML, `gen`, and alt renderers cheap later |

---

## 10. The explainer toolkit — batteries included

The scope from [PLAN.md D3](PLAN.md) — math, diagrams, code, data viz, slides — isn't a
list of *domains we allow*. It's a promise to ship each one as a **designed widget**
rather than a pile of primitives you assemble yourself. That turns out to be the clearest
visible difference from Manim, and it's worth being precise about why.

Manim has primitives in all five areas. Checked against the v0.22.1 reference: `Graph` and
`DiGraph` with NetworkX layouts, `Axes` / `FunctionGraph` / `ParametricFunction` /
`ImplicitFunction` for plotting, a `Table` family, a `Code` class, and the best math
typesetting in the business. What it *doesn't* have is the assembled thing — a bar chart
with a legend, an architecture diagram with routed edges, a code block that reveals line
by line. Each of those is a weekend project on top of Manim, and everyone building
explainers rebuilds them.

**This isn't scope creep.** Widgets implement the public node contract from
[D7](PLAN.md); they live *outside* the ~15 core verbs and ship as composites. A large
widget library is exactly what a small core is for.

### 10.1 Code — `P3`

Developer content is mostly code on screen, and static code on screen is the least of it.

```python
code = s.code(file="server.py", lines="40-58", ref="HEAD~3")   # from the repo, at a ref
s.say("The handler starts by validating the token.")
code.reveal("40-44")                                            # progressive, rest dimmed
s.beat()

code.focus(code.token("yield"))                                 # token-level, not line-level
s.callout(code.token("yield"), "control returns to the caller here")
s.beat()

code.diff(to="server.py@HEAD")                                  # animated diff to current
```

| Feature | Notes |
|---|---|
| Progressive line reveal with dimming | `reveal="40-44"` |
| **Animated diffs between two versions** | Insertions slide in, deletions fade, moved lines travel. The headline feature for dev content |
| **Execution trace** | Step a highlight through lines with a live variable panel beside it — a visual debugger for algorithm explainers |
| **Terminal session widget** | Typed command, streamed output, prompt, exit code, ANSI colour |
| **Source pulled from the repo at a git ref** | `file=`, `lines=`, `ref=` — your video can't silently drift from the code it describes |
| Token-level selection and callouts | `code.token("yield")`, auto-positioned to avoid overlap |
| Side-by-side comparison panes | |

*Manim has exactly one class here — `Code`, static, pygments-highlighted. Reveal, diff,
trace and terminal are all absent.*

### 10.2 Diagrams — `P3`

```python
arch = s.diagram("""
    client -> gateway -> {auth, orders}
    orders -> db [label="SQL"]
""", layout="layered")

s.say("A request arrives at the gateway.")
arch.flow("client -> gateway")        # a pulse travels the edge
s.beat()
arch.focus("orders")
```

| Feature | Notes |
|---|---|
| **Text shorthand input** | Mermaid/DOT-flavoured, for the fast path; full Python for the rest |
| **Orthogonal edge routing** | Manhattan routing that avoids boxes and other edges — the thing nobody wants to implement |
| Auto-sized boxes that fit their labels | |
| Layouts: layered (Sugiyama), tree, force, circular | |
| Readable edge labels | Placed and background-knocked-out automatically |
| **Flow pulses along edges** | Animate a request/packet traversing the graph |
| **Sequence diagrams** | Lifelines, messages, activation bars — for API and protocol explainers |
| **State machines** | With active-state highlighting driven by narration |
| Swimlanes | |
| Tree / AST view with expand–collapse animation | |

*Manim covers node-link graphs well via `Graph`/`DiGraph` + NetworkX. Architecture
diagrams with routed edges, sequence diagrams, state machines and swimlanes have no
equivalent.*

### 10.3 Data visualisation — `P3`

```python
chart = s.plot.bar(sales, x="quarter", y="revenue", by="region", stacked=True)
s.say("Revenue climbed through the year.")
s.beat()

chart.data = sales_next_year      # bars re-sort and re-scale as one animation
s.beat(1.2)
```

| Feature | Notes |
|---|---|
| Bar (grouped, stacked), line, area, scatter, pie/donut, heatmap, small multiples | |
| **Dataset transitions come free from state-diff** | Assign `chart.data` and bars re-sort, axes re-scale, lines redraw. The single most visible payoff of [§3](#3-animation) |
| Input from list, dict, CSV, or DataFrame | |
| Automated axes, ticks, legends, value labels | |
| Progressive draw synced to narration | The line draws left-to-right as you describe it |
| Annotation callouts anchored to data points | Survive re-layout and data changes |
| Theme-consistent, contrast-checked categorical palettes | |

*This is Manim's thinnest area relative to its reputation: superb **function** plotting
(`Axes`, `FunctionGraph`, `ImplicitFunction`, log scales), but exactly one categorical
chart class — `BarChart`. No line/area/scatter/pie/heatmap chart types, no legend system,
no data-frame input.*

### 10.4 Math — `P3`

```python
eq = s.math("a^2 + b^2 = c^2")
s.focus(eq.part("c^2"))                       # select by LaTeX substring, not glyph index

s.derive([                                     # auto-aligned derivation chain
    "a^2 + b^2 = c^2",
    "c^2 = 9 + 16",
    "c = 5",
])
```

| Feature | Notes |
|---|---|
| **Subterm selection by LaTeX substring** | `eq.part("c^2")` instead of counting glyph indices — the single biggest ergonomic gain over Manim here |
| **Derivation chains** | `s.derive([...])` aligns steps on shared terms and morphs between them |
| Term-by-term equation morphing | |
| Geometry with auto labels, angle marks, congruence ticks | |
| Number lines, planes, vector fields, function plots | |

*Manim's strongest domain by a wide margin — `Tex`, `MathTex`, `MathTexPart`, `Typst`,
`TransformMatchingTex`, and the whole graphing suite. Honest assessment: Slate's only real
gains here are substring-based subterm selection and derivation chains. On raw math
capability we will not catch up, and shouldn't claim to.*

### 10.5 Slides & structure — `P5`

| Feature | Notes |
|---|---|
| Every `beat()` is a slide break | Same scene exports as video *or* deck |
| Chapters with auto-generated title cards and a progress indicator | |
| Speaker notes generated from `say()` text | |
| Presenter mode | |

*`manim-slides` (third-party) plus `--save_sections` cover much of this for Manim.*

### 10.6 Cross-cutting polish — `P1`–`P5`

The features that make output look like someone made it on purpose.

| Feature | Phase | Notes |
|---|---|---|
| **Auto-framing camera** | P1 | `camera.fit(node, pad=32)`, `camera.follow(node)` — no zoom arithmetic |
| **Spotlight and lens** | P1 | Dim-everything-except-subject; magnify a region in place |
| **Hand-drawn annotation style** | P3 | Rough circles, underlines, arrows over any node — the Excalidraw aesthetic, which nothing in Manim offers |
| **Shared-element transitions across scenes** | P5 | A node present in two scenes travels across the cut instead of cutting |
| **Scene stitching** | P5 | `slate render scenes/` assembles a directory into one video with transitions |
| Picture-in-picture / talking-head overlay track | P5 | |
| Burned-in captions and a branding layer | P5 | |

---

## 11. What Slate has that Manim doesn't

> **Verified against Manim Community Edition 0.22.1** (PyPI metadata and the v0.22.1
> documentation), checked 2026-12-13. Manim moves fast — re-verify before quoting any of
> this publicly. The 3b1b branch is not considered here; it's a different tool with a
> different contract.

### The real differences

**The most visible one is [§10](#10-the-explainer-toolkit--batteries-included):** Manim has
primitives across all five content areas but ships almost none of the *assembled* widgets
— no legend-bearing charts, no routed-edge architecture diagrams, no sequence diagrams,
no code reveal/diff/trace, no terminal. That gap is where most of an explainer author's
weekend goes. Beyond the toolkit, the structural differences:

**1. State-diff animation instead of play calls.** Manim's `.animate` syntax
(`obj.animate.shift(RIGHT)`) interpolates a *method call*, and you still wrap every one
in `self.play(...)` and name the transition for anything structural (`Transform`,
`ReplacementTransform`, `FadeIn`). Slate diffs *scene state*: you assign attributes, and
`beat()` works out what changed and how to animate it, across the whole scene at once.
→ *Fairness note: `.animate` is genuinely close for single-object property changes. The
difference is scene-wide diffing and never wrapping anything.*

**2. Layout that re-solves.** Manim's `next_to()`, `arrange()` and `arrange_in_grid()`
compute positions once, at the moment you call them. Change a label's text and the
positions are stale until you re-run the arrangement yourself. Slate has a layout *pass*:
containers re-solve on every state and every frame size, so content changes reflow
automatically.

**3. Responsive multi-aspect export.** Manim has `--resolution` and `-q` quality presets,
and the docs are explicit that there's no aspect-ratio flag — aspect is implied by
resolution, and nothing re-composes the scene. Slate authors once and exports 16:9, 9:16
and 1:1 with the composition re-solved per aspect. This is a direct consequence of #2 and
is hard to retrofit onto baked coordinates.

**4. An edit-save-refresh loop.** Manim has `-l/--live-preview` (an interactive OpenGL
window) and `--enable_gui`, which is live *interaction* with a running scene. What's not
documented is re-rendering on file save, or seeking along a timeline. Slate's
`slate watch` re-renders when you save and seeks to the beat you just edited.
→ *Fairness note: Manim depends on `watchdog`, so something in this area may exist
undocumented or in progress.*

**5. A theme system.** Manim gives you a constants palette (`BLUE`, `YELLOW`, …) applied
per object. There are no semantic tokens, no type scale, no paired light/dark themes and
no contrast checking. Slate has one `Theme` object and `color="accent"` resolves through
it — and the stated goal is that zero styling input produces something publishable.

**6. Narration as a core concern.** Voiceover in Manim is `manim-voiceover`, a
third-party plugin. In Slate, `say()` is a core verb that sets the beat's hold duration,
generates captions from the same string, and works fully offline with no provider
configured. Narration and animation stay in one file and one timing model.

**7. A genuinely pip-only install.** Manim still needs system packages on two of three
platforms: `brew install cairo pkg-config` on macOS, and a C compiler plus Python,
Pango and Cairo development headers on Linux, because ManimPango and pycairo build from
source. Slate's rasterizer is `skia-python`, which ships wheels for macOS arm64 and
x86_64, manylinux aarch64 and x86_64, and Windows, across CPython 3.9–3.15. No compiler,
no headers, no Homebrew.

**8. A documented, serializable IR.** Manim's scene state lives in Python objects with no
serialization format. Slate's IR is JSON with a version tag, which is what makes the YAML
front end, `slate gen`, cross-machine caching and alternative renderers cheap rather than
rewrites.

**9. No privileged internals.** Manim has a plugin system, but built-in Mobjects don't go
through it. Slate's built-in nodes implement the same public contract third-party nodes
do, which is the only reliable way to keep that contract honest.

### What Manim already does — not claimed here

Listed explicitly so nobody repeats a stale talking point. Several of these were on an
earlier draft of our differentiator list and were removed after checking:

- **Caches rendered animation segments.** `--disable_caching` and a `manim cache`
  subcommand exist. Incremental rendering is not a Slate invention; Slate's version is
  finer-grained and feeds a live preview, which is a difference of degree.
- **Needs no system ffmpeg.** Manim depends on `av` (PyAV), which bundles the ffmpeg
  libraries. "You must install ffmpeg" is out of date.
- **Does math without a system TeX install.** The `manim[typst]` extra bundles the Typst
  compiler. LaTeX is documented as *optional*, needed only for typeset formulas.
- **Has GPU rendering.** `moderngl` and `moderngl-window` are core dependencies, with an
  OpenGL renderer and shader options.
- **Has 3D.** `ThreeDScene` and a 3D camera have existed for years. Slate has nothing here
  until P6, and even then a viewport node won't match Manim's breadth.
- **Exports many formats.** png, png-sequence, gif, mp4, webm, mov, plus transparent
  output and `--save_sections`.
- **Has subtitle support** (`srt` dependency) and **syntax-highlighted code** (`pygments`,
  the `Code` mobject).
- **Has a far larger primitive library**, ten years of worked examples, a plugin
  ecosystem, and an actual community. This is the real moat and it isn't close.

### The honest summary

Every item in "real differences" is about **authoring ergonomics** — how fast you get from
an idea to a video you'd publish, and how much of the work is layout arithmetic and
transition bookkeeping. None of it is about capability.

Slate will not be more powerful than Manim. For a sufficiently complex mathematical
animation, Manim remains the right tool, and will keep being the right tool. The bet is
that most technical explainers aren't that animation, and that the people making them are
paying Manim's authoring cost without needing Manim's ceiling.

If that bet is wrong, the honest outcome is that Slate is a nicer front end for a
narrower job — which is still worth building, just not worth overselling.

---

## 12. Feature → phase index

| Phase | Headline capability |
|---|---|
| **P0** | IR, backend protocol, Skia surface, mp4 out, plugin registration, [D5](PLAN.md) seams |
| **P1** | Layout, core verbs, state-diff animation, theme, node contract |
| **P2** | `slate watch`, frame cache, scrubbing, good errors |
| **P3** | Math, code, plots, tables, diagrams, snapshot tests |
| **P4** | Narration, TTS adapters, alignment, captions |
| **P5** | Responsive export, slides, gif/webm, transparency, nudge-and-emit |
| **P6** | 3D viewport node, projection anchors |
| **P7** | YAML front end, `slate gen`, documented plugin API |
| **P8** | Docs, gallery, v1.0 |
