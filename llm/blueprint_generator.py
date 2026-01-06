from __future__ import annotations

import json
import os
from typing import Any, Dict

from groq import Groq
from dotenv import load_dotenv

# Load environment from .env if present (non-invasive, won't override existing env)
load_dotenv(override=False)


BLUEPRINT_SCHEMA_EXAMPLE = {
    "title": "",
    "global": {
        "resolution": [1920, 1080],
        "fps": 30,
        "background": "dark_grid",
        "lanes": ["Client", "Server"],
    },
    "scenes": [
        {
            "scene_id": 1,
            "narration": "",
            "educational_text": [
                "Short explanation line",
                "Optional second line"
            ],
            "layout": {
                "heading": {
                    "text": "",
                    "position": "top_center"
                }
            },
            "elements": [
                {
                    "id": "arrow1",
                    "type": "arrow",
                    "from": "client",
                    "to": "server",
                    "color": "#FFFFFF",
                    "label": "",
                },
                {
                    "id": "wave1",
                    "type": "wave",
                    "from": "client",
                    "to": "server",
                    "color": "#FF3B3B",
                    "amplitude": 0.3,
                    "frequency": 2.0
                }
            ],
            "animations": [
                {"target": "heading", "action": "type_in", "duration": 1.0},
                {"target": "client_lane", "action": "glow", "color": "#66B2FF", "duration": 0.8},
                {"target": "arrow1", "action": "draw_and_move", "duration": 1.2},
                {"target": "wave1", "action": "flow", "duration": 1.4}
            ]
        }
    ]
}


def _require_api_key() -> str:
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY not set. Please set the environment variable.")
    return key


def _client() -> Groq:
    return Groq(api_key=_require_api_key())


def generate_blueprint(script: Dict[str, Any], style_profile: str, model: str | None = None) -> Dict[str, Any]:
    """Convert a script and style profile into an animation blueprint JSON.

    The blueprint intentionally constrains visuals to the target Manim feature set.
    """
    system = (
        "You are a visual instruction planner for Manim animations. "
        "Follow the provided visual style strictly. "
        "Output ONLY valid JSON matching the blueprint schema."
    )

    user = (
        "STYLE PROFILE (verbatim, authoritative):\n\n" + style_profile + "\n\n"
        "SCRIPT JSON (authoritative):\n\n" + json.dumps(script, ensure_ascii=True) + "\n\n"
        "Task: Convert the script into a deterministic animation blueprint.\n"
        "Rules:\n"
        "- Use exactly two vertical lanes: Client (left), Server (right).\n"
        "- Dark grid background. Minimal, clean visuals.\n"
        "- For new headings, use typing effect (type_in).\n"
        "- Use gentle glow on the active side (glow).\n"
        "- Use white arrows for requests, red sinusoidal wave for data flow.\n"
        "- Keep durations between 0.6 and 2.0 seconds.\n"
        "- Prefer simple positions: top_center, left, right, center.\n"
        "- Include the scene narration in each scene.\n"
        "- Use element types: heading, arrow, text, wave, highlight.\n"
        "- Every scene MUST include 'educational_text' with 1–2 short lines explaining WHAT happens and WHY it matters.\n"
        "- For structural items (e.g., Header, Payload, Signature, Client/Server labels), prefer text with style 'boxed' to improve legibility.\n"
        "- Ensure at least one dynamic visual per scene (arrow or wave), and a lane glow on the active side.\n"
        "- Use only animation actions: type_in, glow, draw_and_move, appear, fade_out, flow.\n\n"
        "Blueprint JSON schema example (not a template, but structure):\n"
        + json.dumps(BLUEPRINT_SCHEMA_EXAMPLE, indent=2)
    )

    used_model = model or os.getenv("GROQ_MODEL")
    if not used_model:
        raise RuntimeError("No model specified. Set GROQ_MODEL in .env or pass --model.")

    resp = _client().chat.completions.create(
        model=used_model,
        temperature=0.2,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )

    content = resp.choices[0].message.content
    data = json.loads(content)

    # Validation helpers
    def _is_valid_scene(scene: Dict[str, Any]) -> bool:
        # educational_text must exist and be 1-2 short lines
        et = scene.get("educational_text")
        if not isinstance(et, list) or not et or len(et) > 2:
            return False
        # must have at least one visual element (arrow, wave, or boxed text)
        elements = scene.get("elements", [])
        has_visual = False
        for el in elements:
            if el.get("type") in ("arrow", "wave"):
                has_visual = True
                break
            if el.get("type") == "text" and el.get("style") == "boxed":
                has_visual = True
                break
        if not has_visual:
            return False
        # must include motion reinforcing visuals: presence of at least one dynamic action
        anims = scene.get("animations", [])
        has_motion = any(a.get("action") in ("draw_and_move", "flow", "glow") for a in anims)
        if not has_motion:
            return False
        return True

    def _validate_bp(bp: Dict[str, Any]) -> bool:
        if not isinstance(bp, dict) or "scenes" not in bp:
            return False
        scenes = bp.get("scenes")
        if not isinstance(scenes, list) or not scenes:
            return False
        return all(_is_valid_scene(s) for s in scenes)

    if not _validate_bp(data):
        # Attempt one strict regeneration
        fix_user = (
            "The previous blueprint missed mandatory educational content. Regenerate a complete blueprint.\n"
            "Strict rules:\n"
            "- Every scene includes 'educational_text' (1–2 short lines).\n"
            "- Each scene has at least one visual element (arrow, wave, or boxed text).\n"
            "- Include motion via 'draw_and_move', 'flow', or 'glow'.\n"
            "Return ONLY JSON.\n\n"
            "SCRIPT JSON:\n" + json.dumps(script, ensure_ascii=True) + "\n\n"
            "STYLE PROFILE:\n" + style_profile + "\n"
        )
        resp2 = _client().chat.completions.create(
            model=used_model,
            temperature=0.2,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": fix_user},
            ],
        )
        content2 = resp2.choices[0].message.content
        data2 = json.loads(content2)
        if not _validate_bp(data2):
            raise ValueError("Blueprint invalid: scenes must include educational_text and dynamic visuals.")
        return data2

    return data


__all__ = ["generate_blueprint", "BLUEPRINT_SCHEMA_EXAMPLE"]
