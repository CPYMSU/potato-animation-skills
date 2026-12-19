"""Offline adaptations only. See ../SOURCES.md and ../licenses for upstream terms."""
import math

from PIL import Image


# Karem, MIT, copyright (c) 2026 Karem.
# scripts/spritesheet_to_animation.py: extracted cut-point calculation.
def bounds(total, n):
    """Evenly distributed integer cut points 0..total into n cells."""
    return [round(i * total / n) for i in range(n + 1)]


# Adapted from generate_spritesheet.py:build_prompt. Changed for explicit phase
# order, motion types, non-loops and transparent cells. No service integration.
def build_prompt(motion, rows, cols, phases, loop):
    return (
        "Take the SUPPLIED IMAGE as the one and only reference character. "
        "Keep the design, view, scale and lighting stable. "
        f"Produce ONE image that is a SPRITE SHEET: a perfectly regular {cols}x{rows} grid "
        f"({len(phases)} complete poses). Read left to right, then down. "
        "Keep a shared registration point and transparent safety margins. "
        "No labels, borders, background, cast shadows or cropped parts. "
        + ("Continue into the first pose without copying it. " if loop else
           "End on the described action, without resetting. ")
        + motion + "\n" + "\n".join(f"{i+1}. {phase}" for i, phase in enumerate(phases))
    )


# Clad3815/character-sprite-maker, Apache-2.0, scripts/validate_atlas.py.
# Modified: extracted pixel checks and removed request parsing and CLI.
def color_distance(red: int, green: int, blue: int, key: tuple[int, int, int]) -> float:
    return math.sqrt((red - key[0]) ** 2 + (green - key[1]) ** 2 + (blue - key[2]) ** 2)


def iter_rgba_pixels(image: Image.Image):
    data = image.convert("RGBA").tobytes()
    for index in range(0, len(data), 4):
        yield data[index], data[index + 1], data[index + 2], data[index + 3]


def visible_chroma_key_leaks(image: Image.Image, chroma_key: tuple[int, int, int], threshold: float, alpha_threshold: int = 16) -> dict[str, int]:
    exact = 0
    near = 0
    for red, green, blue, alpha in iter_rgba_pixels(image):
        if alpha <= alpha_threshold:
            continue
        distance = color_distance(red, green, blue, chroma_key)
        if distance <= 1:
            exact += 1
        if distance <= threshold:
            near += 1
    return {"exact": exact, "near": near}
