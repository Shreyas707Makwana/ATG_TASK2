# Visual Learning Pattern Analysis + AI Video Synthesis System

Demo video (Google Drive): https://drive.google.com/file/d/1gDeZkC8tpoaGJNg6jH9wfM42Uw4IzOuE/view?usp=sharing

This project generates educational MP4 videos in a specific, pre-defined visual style using an AI planning pipeline with Groq (LLM) and Manim (renderer). It is not a text-to-video model. The AI produces structured animation instructions; Manim renders the final video.

## Overview
- Input: topic string and `style_profile.md` (visual rules extracted from a reference video).
- AI (Groq):
  1) Topic → Script (title + scene-by-scene narration)
  2) Script + Style → Animation Blueprint (layout, elements, timing)
- Renderer (Manim):
  3) Blueprint → Scene classes generated at runtime
  4) Render all scenes and concatenate into a single MP4.

## Why This Is Not Text-to-Video
- The AI never synthesizes pixels. It produces a JSON blueprint describing deterministic scene elements and animations.
- Manim is the only renderer. The visuals are produced by code, ensuring consistency with `style_profile.md`.

## Architecture
```
ATG2/
 ├─ llm/
 │   ├─ script_generator.py        # Step 1: Topic → Script (Groq)
 │   └─ blueprint_generator.py     # Step 2: Script + Style → Blueprint (Groq)
 ├─ renderer/
 │   ├─ base_scene.py              # Shared background, lanes, helpers
 │   ├─ effects.py                 # Glow, arrow draw, wave flow
 │   └─ scenes/
 │       └─ __init__.py           # Build scene classes from blueprint
 ├─ output/                        # Final video output folder
 ├─ main.py                        # Orchestration & rendering
 ├─ style_profile.md               # Visual style rules (manual extract)
 └─ README.md
```

### ASCII Diagram
```
[ Topic ] ──► [ Groq: Script ] ──► [ Groq: Blueprint ] ──► [ Manim Scene Builder ] ──► [ MP4 ]
                                  (uses style_profile.md)
```

## How AI Generates Blueprints
- Step 1 (Script): Groq generates a JSON script with a title and scenes, each with one core concept and narration.
- Step 2 (Blueprint): Groq ingests the script and `style_profile.md` to emit a structured JSON blueprint. The blueprint uses a constrained vocabulary of elements (`heading`, `arrow`, `wave`, `text`, `highlight`) and actions (`type_in`, `glow`, `draw_and_move`, `appear`, `fade_out`, `flow`).

## How Manim Renders the Video
- A base scene builds a dark grid, two vertical lanes (Client left, Server right), and utility animations:
  - Typing animation for headings
  - Gentle lane glow for emphasis
  - Red glowing sinusoidal wave for data flow
  - Smooth slide/fade transitions
- A builder converts the blueprint into concrete Manim `Scene` subclasses at runtime and renders each.
- FFmpeg concatenates scene clips into a single `output/video.mp4` with consistent resolution and FPS.

## Educational Text Requirement
- Every scene includes an `educational_text` list with 1–2 short lines explaining what happens and why it matters.
- The renderer places these lines near the most relevant visual (arrow, boxed text, or wave) using subtle `FadeIn`.
- The scene narration continues to appear as a bottom caption for readability.
- Blueprints missing `educational_text` or dynamic visuals are rejected and regenerated once with stricter rules.

## Manual Steps Required by the Engineer
Follow these steps on your machine (Windows instructions apply; adjust for macOS/Linux as needed):

1) Install Python 3.10+
- Download from https://www.python.org/downloads/
- During installation, enable "Add Python to PATH".

2) Create & activate a virtual environment
```bash
python -m venv .venv
.venv\Scripts\activate
```

3) Install Manim Community Edition and dotenv
- Install system dependencies (FFmpeg is required separately; see step 4).
- Install Manim in the virtual environment:
```bash
pip install manim groq python-dotenv
```

4) Install FFmpeg
- Download FFmpeg for Windows: https://www.gyan.dev/ffmpeg/builds/
- Unzip and add `bin` folder to your PATH (so `ffmpeg` runs in a terminal).

5) Configure environment with .env (recommended)
- Copy `.env.example` to `.env` and set your key:
```bash
copy .env.example .env
```
Edit `.env` and set:
```
GROQ_API_KEY=YOUR_KEY_HERE
GROQ_MODEL=YOUR_MODEL_HERE
```
Note: `.env` is ignored by git via `.gitignore`.

6) Alternative: Set GROQ_API_KEY via environment (no .env)
- Create an API key at https://console.groq.com
- Set for current session (CMD): `set GROQ_API_KEY=YOUR_KEY_HERE`
- Set for current session (PowerShell): `$env:GROQ_API_KEY="YOUR_KEY_HERE"`
- Persistent (CMD): `setx GROQ_API_KEY "YOUR_KEY_HERE"` (open a new terminal after)

7) Verify environment
```bash
python -c "import manim,groq; print('OK')"
ffmpeg -version
```

8) Run the project end-to-end
```bash
# From repository root
source .venv/Scripts/activate
python main.py --topic "Topic of Video"
```
- Output will be at `output/video.mp4`.

### Optional Dry Run (No Rendering)
```bash
python main.py --topic "How JWT authentication works" --dry-run
```
Prints the generated script and blueprint JSON instead of rendering.

## Manual vs Automated Steps
- Manual: Install Python, Manim, FFmpeg, Groq client; set `GROQ_API_KEY`; choose topic.
- Automated: Script generation, blueprint generation, scene building, rendering, and concatenation.

## Style Fidelity
- The blueprint generation step feeds `style_profile.md` verbatim into the Groq prompt, forcing the AI to respect style choices.
- The Manim layer enforces the dark grid, two-lane layout, minimal elements, gentle glow, typing effect, red sinusoidal wave, and smooth transitions.

## Configuration
- Model: Only Groq API is supported (e.g., `llama-3.1-70b-versatile`).
- Resolution/FPS: Controlled by the blueprint `global` block; default 1920x1080 @ 30 FPS.

## Future Extensions
- Gemini fallback (not implemented): add a provider interface and a `--provider` flag.
- Narration audio: TTS track generation and audio syncing in Manim.
- Sound effects for transitions and data flows.
- Asset library for icons and diagrams.

## Troubleshooting
- If rendering fails with FFmpeg not found: re-check PATH.
- If Groq returns non-JSON: ensure `GROQ_API_KEY` is valid and the model is available.
- If Groq returns 400 model_decommissioned: pick a currently supported model in Groq Console and set `GROQ_MODEL` in `.env`, or pass `--model` on the CLI.
- If visuals look off-style: refine `style_profile.md` and re-run.
