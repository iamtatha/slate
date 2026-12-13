"""The phase-0 proof: a 5-second scene in about ten lines.

    slate render examples/hello.py
"""

from slate import scene


@scene(size=(1280, 720))
def hello(s):
    s.title("hello from slate")
    dot = s.circle(r=56, fill="accent", x=200, y=420)
    box = s.rect(200, 200, stroke="warn", stroke_width=4, y=420)

    dot.x = s.width - 200          # mutate state...
    box.rotation = 0.785
    s.beat(2.0, hold=0.4)          # ...and the diff becomes the animation

    dot.fill = "ok"
    dot.r = 90
    box.scale = 0.4
    s.beat(1.6, hold=0.6, easing="out-back")
