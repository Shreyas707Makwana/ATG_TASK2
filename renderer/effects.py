from __future__ import annotations

from typing import Tuple

from manim import VGroup, WHITE, RED, FadeIn, FadeOut, Animation, Create, MoveAlongPath, rate_functions
from manim import Line, VMobject


def make_glow(mobj: VMobject, color=WHITE, layers: int = 4, max_stroke: float = 14, base_opacity: float = 0.15) -> VGroup:
    group = VGroup()
    widths = [max_stroke * (i + 1) / layers for i in range(layers)]
    for w in widths:
        dup = mobj.copy()
        dup.set_stroke(color=color, width=w, opacity=base_opacity * max(0.2, 1 - w / (max_stroke + 1)))
        dup.set_fill(opacity=0)
        group.add(dup)
    return group


def draw_and_move_arrow(arrow: VMobject, duration: float = 1.2) -> Animation:
    return Create(arrow, run_time=duration, rate_func=rate_functions.ease_in_out_sine)


def flow_along(path: VMobject, tracer: VMobject | None = None, duration: float = 1.4) -> Animation:
    target = tracer if tracer is not None else path.copy().set_stroke(color=RED, width=6)
    return MoveAlongPath(target, path, run_time=duration, rate_func=rate_functions.ease_in_out_sine)
