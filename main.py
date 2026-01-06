from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Type

from manim import config, tempconfig
from dotenv import load_dotenv, find_dotenv

from llm.script_generator import generate_script
from llm.blueprint_generator import generate_blueprint
from renderer.scenes import build_scenes_from_blueprint


PROJECT_ROOT = Path(__file__).parent

# Load .env early so imported modules can see env vars when they first use them
_dotenv_path = find_dotenv(usecwd=True)
if _dotenv_path:
    load_dotenv(_dotenv_path, override=False)
STYLE_PATH = PROJECT_ROOT / "style_profile.md"
OUTPUT_DIR = PROJECT_ROOT / "output"
TEMP_MEDIA_DIR = PROJECT_ROOT / ".media"


def read_style() -> str:
    return STYLE_PATH.read_text(encoding="utf-8")


def render_scenes(scene_classes: List[type], pixel_width: int = 1920, pixel_height: int = 1080, frame_rate: int = 30) -> List[Path]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    TEMP_MEDIA_DIR.mkdir(parents=True, exist_ok=True)

    movie_paths: List[Path] = []

    for SceneClass in scene_classes:
        with tempconfig({
            "pixel_width": pixel_width,
            "pixel_height": pixel_height,
            "frame_rate": frame_rate,
            "media_dir": str(TEMP_MEDIA_DIR),
            "disable_caching": True,
            "verbosity": "WARNING",
        }):
            scene = SceneClass()
            scene.render()
            movie_path = Path(scene.renderer.file_writer.movie_file_path)
            movie_paths.append(movie_path)
            print(f"Rendered: {movie_path}")

    return movie_paths


def concat_videos_ffmpeg(parts: List[Path], output: Path):
    if not parts:
        raise RuntimeError("No scene videos to concatenate.")
    list_file = OUTPUT_DIR / "concat_list.txt"
    with list_file.open("w", encoding="utf-8") as f:
        for p in parts:
            f.write(f"file '{p.as_posix()}'\n")

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(list_file),
        "-c", "copy",
        str(output),
    ]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)


def main():
    parser = argparse.ArgumentParser(description="Visual Learning Pattern Analysis + AI Video Synthesis System")
    parser.add_argument("--topic", type=str, required=True, help="Educational topic, e.g., 'How JWT authentication works'")
    parser.add_argument("--model", type=str, default=None, help="Groq model name (or set GROQ_MODEL in .env)")
    parser.add_argument("--dry-run", action="store_true", help="Skip rendering; print script and blueprint.")
    args = parser.parse_args()

    style_profile = read_style()

    # Resolve model from CLI or env
    model = args.model or os.getenv("GROQ_MODEL")
    if not model:
        raise SystemExit("No model specified. Set GROQ_MODEL in .env or pass --model.")

    script = generate_script(args.topic, model=model)
    blueprint = generate_blueprint(script, style_profile, model=model)

    if args.dry_run:
        print(json.dumps({"script": script, "blueprint": blueprint}, indent=2))
        return

    global_cfg = blueprint.get("global", {})
    width, height = global_cfg.get("resolution", [1920, 1080])
    fps = int(global_cfg.get("fps", 30))

    scene_classes = build_scenes_from_blueprint(blueprint)
    parts = render_scenes(scene_classes, pixel_width=width, pixel_height=height, frame_rate=fps)

    final_out = OUTPUT_DIR / "video.mp4"
    concat_videos_ffmpeg(parts, final_out)
    print(f"Final video written to: {final_out}")


if __name__ == "__main__":
    main()
