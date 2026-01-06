from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
from manim import *
from .effects import make_glow, draw_and_move_arrow, flow_along


LEFT_LANE_X = -3.5
RIGHT_LANE_X = 3.5
LANE_TOP_Y = 3.0
LANE_BOTTOM_Y = -3.0


class BaseEduScene(Scene):
    """Base scene that applies shared background and helpers."""

    def setup_background(self):
        grid = NumberPlane(
            x_range=[-8, 8, 1], y_range=[-4.5, 4.5, 1],
            background_line_style={"stroke_color": GREY_B, "stroke_opacity": 0.25, "stroke_width": 1},
        )
        self.add(grid)

        left_lane = Line([LEFT_LANE_X, LANE_BOTTOM_Y, 0], [LEFT_LANE_X, LANE_TOP_Y, 0], color=GREY_D)
        right_lane = Line([RIGHT_LANE_X, LANE_BOTTOM_Y, 0], [RIGHT_LANE_X, LANE_TOP_Y, 0], color=GREY_D)

        client_label = Text("Client", color=GREY_A).scale(0.6).to_edge(LEFT).shift(UP*3.4)
        server_label = Text("Server", color=GREY_A).scale(0.6).to_edge(RIGHT).shift(UP*3.4)

        self.add(left_lane, right_lane, client_label, server_label)

    def type_heading(self, text: str, position: str = "top_center", duration: float = 1.0) -> Mobject:
        heading = Text(text, color=WHITE).scale(0.9)
        if position == "top_center":
            heading.to_edge(UP).shift(DOWN*0.4)
        elif position == "center":
            heading.move_to(ORIGIN)
        elif position == "left":
            heading.to_edge(LEFT).shift(UP*2.8)
        elif position == "right":
            heading.to_edge(RIGHT).shift(UP*2.8)
        letters = VGroup(*heading)
        self.play(LaggedStart(*[Write(letter) for letter in letters], run_time=duration, lag_ratio=0.05))
        return heading

    def lane_center(self, which: str) -> np.ndarray:
        if which.lower() == "client":
            return np.array([LEFT_LANE_X, 0, 0])
        return np.array([RIGHT_LANE_X, 0, 0])

    def build_arrow(self, origin_side: str, dest_side: str, color: str = "#FFFFFF", label: str | None = None) -> VGroup:
        start = self.lane_center(origin_side)
        end = self.lane_center(dest_side)
        start = start + np.array([0.6, 0, 0]) if origin_side == "client" else start - np.array([0.6, 0, 0])
        end = end - np.array([0.6, 0, 0]) if dest_side == "server" else end + np.array([0.6, 0, 0])
        arr = Arrow(start=start, end=end, color=color, buff=0.2)
        group = VGroup(arr)
        if label:
            t = Text(label, color=GREY_A).scale(0.4).next_to(arr, UP)
            group.add(t)
        return group

    def build_wave(self, origin_side: str, dest_side: str, color: str = "#FF3B3B", amplitude: float = 0.3, frequency: float = 2.0) -> VMobject:
        start = self.lane_center(origin_side)
        end = self.lane_center(dest_side)
        length = end[0] - start[0]

        def func(t: float) -> np.ndarray:
            x = start[0] + t * (length)
            y = 0.6 * np.sin(frequency * TAU * t) * amplitude
            return np.array([x, y, 0])

        wave = ParametricFunction(func, t_range=[0, 1], color=color, stroke_width=5)
        return wave

    def build_box(self, text: str, side: str, width: float = 3.2, height: float = 1.2) -> VGroup:
        center = self.lane_center(side)
        box = RoundedRectangle(corner_radius=0.15, width=width, height=height, stroke_color=GREY_B, fill_color=GREY_E, fill_opacity=0.15)
        box.move_to(center + np.array([0, 1.0, 0]))
        label = Text(text, color=WHITE).scale(0.5).move_to(box.get_center())
        return VGroup(box, label)

    def _wrap_text(self, text: str, max_chars: int = 68) -> str:
        words = text.split()
        lines = []
        current = []
        count = 0
        for w in words:
            if count + len(w) + (1 if current else 0) <= max_chars:
                current.append(w)
                count += len(w) + (1 if current else 0)
            else:
                lines.append(" ".join(current))
                current = [w]
                count = len(w)
        if current:
            lines.append(" ".join(current))
        return "\n".join(lines)

    def build_caption(self, text: str) -> VGroup:
        wrapped = self._wrap_text(text)
        # Box slightly above bottom edge for readability
        box = RoundedRectangle(corner_radius=0.12, width=10.0, height=2.0, stroke_color=GREY_B, fill_color=GREY_E, fill_opacity=0.14)
        box.to_edge(DOWN).shift(UP*0.6)
        label = Text(wrapped, color=WHITE).scale(0.45)
        label.move_to(box.get_center())
        return VGroup(box, label)

    def lane_glow(self, which: str, color: str = "#66B2FF") -> VGroup:
        x = LEFT_LANE_X if which == "client" else RIGHT_LANE_X
        base = Line([x, LANE_BOTTOM_Y, 0], [x, LANE_TOP_Y, 0])
        glow = make_glow(base, color=color)
        return glow

    def play_glow(self, which: str, color: str = "#66B2FF", duration: float = 0.8):
        glow = self.lane_glow(which, color)
        self.add(glow)
        self.play(FadeIn(glow, run_time=duration, shift=UP*0.1))
        self.play(FadeOut(glow, run_time=duration/2))

    def construct_from_spec(self, spec: Dict[str, Any]):
        self.setup_background()

        objects: Dict[str, Mobject] = {}

        layout = spec.get("layout", {})
        heading_spec = layout.get("heading")
        if heading_spec:
            heading = self.type_heading(
                heading_spec.get("text", ""),
                position=heading_spec.get("position", "top_center"),
                duration=_clamp_float(spec, ["animations"], default=1.0),
            )
            objects["heading"] = heading

        for el in spec.get("elements", []):
            et = el.get("type")
            eid = el.get("id", et)
            if et == "arrow":
                grp = self.build_arrow(el.get("from", "client"), el.get("to", "server"), el.get("color", "#FFFFFF"), el.get("label"))
                objects[eid] = grp
            elif et == "wave":
                wave = self.build_wave(el.get("from", "client"), el.get("to", "server"), el.get("color", "#FF3B3B"), float(el.get("amplitude", 0.3)), float(el.get("frequency", 2.0)))
                objects[eid] = wave
            elif et == "text":
                txt = el.get("text", "")
                style = el.get("style")
                pos = el.get("position", "center")
                if style == "boxed":
                    side = "client" if pos == "left" else ("server" if pos == "right" else "client")
                    grp = self.build_box(txt, side)
                    objects[eid] = grp
                else:
                    t = Text(txt, color=WHITE).scale(0.6)
                    if pos == "left":
                        t.move_to(self.lane_center("client") + np.array([0.0, 1.2, 0]))
                    elif pos == "right":
                        t.move_to(self.lane_center("server") + np.array([0.0, 1.2, 0]))
                    elif pos == "top_center":
                        t.to_edge(UP).shift(DOWN*0.6)
                    else:
                        t.move_to(np.array([0.0, 0.6, 0]))
                    objects[eid] = t
            elif et == "highlight":
                # Lane highlight element (kept as object to allow appear/fade)
                side = "client" if el.get("position") == "left" else "server"
                glow = self.lane_glow(side, color=el.get("color", "#66B2FF"))
                objects[eid] = glow

        for anim in spec.get("animations", []):
            target = anim.get("target")
            action = anim.get("action")
            duration = float(anim.get("duration", 1.0))

            if target in ("client_lane", "server_lane") and action == "glow":
                which = "client" if target == "client_lane" else "server"
                color = anim.get("color", "#66B2FF")
                self.play_glow(which, color=color, duration=duration)
                continue

            mob = objects.get(target)
            if mob is None:
                continue

            if action == "appear":
                self.play(FadeIn(mob, run_time=duration, shift=DOWN*0.2))
                self.add(mob)
            elif action == "fade_out":
                self.play(FadeOut(mob, run_time=duration))
            elif action == "draw_and_move":
                core = mob[0] if isinstance(mob, VGroup) else mob
                self.play(draw_and_move_arrow(core, duration=duration))
                self.add(mob)
            elif action == "flow":
                wave = mob
                tracer = wave.copy().set_stroke(width=8, opacity=0.7)
                glow = make_glow(wave, color=RED, max_stroke=10, base_opacity=0.12)
                self.add(wave, glow)
                self.play(flow_along(wave, tracer=tracer, duration=duration))
            elif action == "type_in":
                # Already typed via heading typing; keep as a short beat.
                self.wait(max(0.2, duration * 0.3))

        # Render educational_text near relevant visuals (1–2 short lines)
        edu_lines = spec.get("educational_text", [])
        if isinstance(edu_lines, list) and edu_lines:
            # Collect potential anchors: arrows, boxed texts, waves, heading
            anchors: List[Tuple[str, Mobject]] = []
            for key, mob in objects.items():
                # VGroup arrow typically has an Arrow core
                if key.startswith("arrow") or (isinstance(mob, VGroup) and any(isinstance(m, Arrow) for m in mob)):
                    anchors.append(("arrow", mob))
            for key, mob in objects.items():
                if key.startswith("wave") or isinstance(mob, VMobject) and not isinstance(mob, VGroup):
                    anchors.append(("wave", mob))
            for key, mob in objects.items():
                if key.startswith("text") or isinstance(mob, VGroup):
                    # Heuristic: boxed text created via build_box returns VGroup(box, label)
                    if isinstance(mob, VGroup) and len(mob) == 2 and isinstance(mob[0], RoundedRectangle):
                        anchors.append(("boxed", mob))
            if "heading" in objects:
                anchors.append(("heading", objects["heading"]))

            def place_near(anchor_type: str, mob: Mobject, txt: str, idx: int) -> Mobject:
                t = Text(txt, color=GREY_A).scale(0.42)
                if anchor_type == "arrow":
                    t.next_to(mob, UP, buff=0.25)
                elif anchor_type == "boxed":
                    t.next_to(mob, DOWN, buff=0.25)
                elif anchor_type == "wave":
                    t.next_to(mob, UP, buff=0.2)
                else:
                    t.next_to(mob, DOWN, buff=0.3)
                # slight horizontal offset for second line to avoid overlap
                if idx == 1:
                    t.shift(RIGHT*0.4)
                return t

            for i, line in enumerate(edu_lines[:2]):
                anchor = anchors[i] if i < len(anchors) else anchors[0] if anchors else ("heading", objects.get("heading", VGroup()))
                atype, amob = anchor
                etxt = place_near(atype, amob, line, i)
                self.play(FadeIn(etxt, run_time=0.4))
                self.add(etxt)

        # Always show narration as a bottom caption for educational clarity
        narration = spec.get("narration")
        if narration:
            caption = self.build_caption(narration)
            self.play(FadeIn(caption, run_time=0.6, shift=UP*0.2))
            # Keep on screen briefly to allow reading
            self.wait(0.8)


def _clamp_float(spec: Dict[str, Any], keys: List[str], default: float) -> float:
    try:
        return float(default)
    except Exception:
        return default
