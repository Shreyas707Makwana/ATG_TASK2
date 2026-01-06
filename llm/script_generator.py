from __future__ import annotations

import json
import os
from typing import Any, Dict

from groq import Groq
from dotenv import load_dotenv

# Load environment from .env if present (non-invasive, won't override existing env)
load_dotenv(override=False)


SCHEMA_EXAMPLE = {
    "title": "",
    "scenes": [
        {
            "scene_id": 1,
            "concept": "",
            "narration": ""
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


def generate_script(topic: str, model: str | None = None) -> Dict[str, Any]:
    """Generate an educational narration script and scene breakdown for a topic.

    Returns a dict matching SCHEMA_EXAMPLE.
    """
    system = (
        "You are an expert educational content designer. "
        "Generate a concise, engaging multi-scene script. "
        "Each scene focuses on ONE core concept. "
        "Return ONLY valid JSON strictly matching the schema. No markdown or prose."
    )

    user = (
        "Topic: " + topic + "\n\n"
        "Required JSON schema (do not include comments):\n"
        + json.dumps(SCHEMA_EXAMPLE, indent=2)
        + "\n\nRules:\n"
        "- Keep 4-7 scenes.\n"
        "- Narration should be 1-3 sentences per scene, concise and spoken-friendly.\n"
        "- Title should be short and clear.\n"
        "- Use only ASCII characters.\n"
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

    # Basic validation
    if not isinstance(data, dict) or "title" not in data or "scenes" not in data:
        raise ValueError("Invalid script JSON returned by LLM.")
    if not isinstance(data["scenes"], list) or not data["scenes"]:
        raise ValueError("Script must contain a non-empty 'scenes' list.")

    for scene in data["scenes"]:
        if not {"scene_id", "concept", "narration"}.issubset(scene.keys()):
            raise ValueError("Each scene must have scene_id, concept, narration.")

    return data


__all__ = ["generate_script"]
