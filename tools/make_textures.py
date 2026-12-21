#!/usr/bin/env python3
"""Build the four Anti-Golem Illager skins from the vanilla illager UV layout.

The base is a 64x64 pillager skin (only its UV layout and opaque pixels are
used). Colours are remapped into a steel / indigo / cyan palette, and the
three shield states add increasingly bright cyan sigils to the forehead,
chest and (at three charges) the bracers.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "tools" / "reference" / "pillager.png"
OUT_DIR = ROOT / "src" / "main" / "resources" / "assets" / "agi" / "textures" / "entity"

STEEL = [
    (0, (10, 12, 18)),
    (25, (27, 31, 42)),
    (60, (63, 70, 88)),
    (110, (106, 116, 136)),
    (160, (168, 179, 196)),
    (205, (214, 223, 235)),
    (255, (246, 250, 255)),
]

VIOLET = [
    (0, (15, 10, 24)),
    (25, (28, 21, 44)),
    (50, (44, 33, 66)),
    (75, (63, 48, 92)),
    (110, (89, 69, 125)),
    (255, (150, 125, 195)),
]

TEAL = {
    0: [
        (0, (12, 16, 22)),
        (40, (38, 47, 58)),
        (80, (63, 75, 90)),
        (130, (100, 115, 132)),
        (170, (135, 150, 168)),
        (220, (188, 201, 216)),
    ],
    1: [
        (0, (12, 24, 30)),
        (40, (24, 67, 78)),
        (80, (38, 102, 116)),
        (130, (62, 164, 181)),
        (170, (95, 204, 219)),
        (220, (163, 238, 247)),
    ],
    2: [
        (0, (14, 34, 42)),
        (40, (27, 101, 114)),
        (80, (45, 153, 168)),
        (130, (82, 220, 235)),
        (170, (125, 244, 251)),
        (220, (201, 252, 255)),
    ],
    3: [
        (0, (16, 40, 50)),
        (40, (32, 120, 135)),
        (80, (54, 180, 195)),
        (130, (98, 233, 245)),
        (170, (145, 250, 255)),
        (220, (220, 255, 255)),
    ],
}

EYE = {0: (83, 91, 104), 1: (88, 227, 243), 2: (195, 252, 255), 3: (225, 255, 255)}
RUNE = {1: (64, 203, 223), 2: (156, 247, 255), 3: (225, 255, 255)}
FILENAMES = {
    0: "anti_golem_illager.png",
    1: "anti_golem_illager_shield1.png",
    2: "anti_golem_illager_shield2.png",
    3: "anti_golem_illager_shield3.png",
}


def luma(r: int, g: int, b: int) -> float:
    return 0.299 * r + 0.587 * g + 0.114 * b


def ramp(stops: list[tuple[float, tuple[int, int, int]]], value: float) -> tuple[int, int, int]:
    if value <= stops[0][0]:
        return stops[0][1]
    for (lo_v, lo_c), (hi_v, hi_c) in zip(stops, stops[1:]):
        if value <= hi_v:
            t = (value - lo_v) / (hi_v - lo_v)
            return tuple(round(a + (b - a) * t) for a, b in zip(lo_c, hi_c))
    return stops[-1][1]


def remap(pixel: tuple[int, int, int, int], state: int) -> tuple[int, int, int, int]:
    r, g, b, a = pixel
    if a == 0:
        return 0, 0, 0, 0
    value = luma(r, g, b)
    if (r, g, b) == (50, 102, 60):  # vanilla eye
        return (*EYE[state], 255)
    if g - r > 8 and abs(g - b) <= 10:  # teal trim
        return (*ramp(TEAL[state], value), 255)
    if max(r, g, b) - min(r, g, b) <= 12:  # skin, cloth, leather shadows
        return (*ramp(STEEL, value), 255)
    if r > g + 10:  # warm hood / robe / leather
        return (*ramp(VIOLET, value), 255)
    return pixel


def paint_rune(im: Image.Image, pixels: list[tuple[int, int]], colour: tuple[int, int, int]) -> None:
    for x, y in pixels:
        if im.getpixel((x, y))[3] == 0:
            continue
        im.putpixel((x, y), (*colour, 255))


def build(src: Image.Image, state: int) -> Image.Image:
    out = Image.new("RGBA", src.size)
    out.putdata([remap(p, state) for p in src.getdata()])
    if state >= 2:
        # pale cyan sclera, so the bright pupils read as a visor
        for x, y in ((9, 14), (14, 14)):
            if out.getpixel((x, y))[:3] == (255, 255, 255):
                out.putpixel((x, y), (208, 252, 255, 255))
    if state >= 1:
        chest = [(25, 28), (26, 28), (25, 29), (26, 29), (25, 30), (26, 30),
                 (24, 30), (27, 30), (25, 31), (26, 31), (25, 32), (26, 32)]
        paint_rune(out, chest, RUNE[state])
    if state >= 2:
        forehead = [(11, 9), (12, 9), (10, 10), (11, 10), (12, 10), (13, 10),
                    (11, 11), (12, 11)]
        paint_rune(out, forehead, RUNE[state])
    if state >= 3:
        # A wider crest plus matching bracers. The arm front face lives at
        # x=44..47, y=50..61 in the shared illager UV sheet.
        crest = [(9, 9), (14, 9), (9, 10), (14, 10)]
        paint_rune(out, crest, RUNE[state])
        bracers = [(44, 51), (47, 51), (44, 52), (45, 52), (46, 52), (47, 52),
                   (45, 53), (46, 53), (45, 54), (46, 54)]
        paint_rune(out, bracers, RUNE[state])
    return out


def main() -> None:
    source = Image.open(REFERENCE).convert("RGBA")
    if source.size != (64, 64):
        raise SystemExit(f"expected a 64x64 illager skin, got {source.size}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for state, name in FILENAMES.items():
        build(source, state).save(OUT_DIR / name)
        print("wrote", OUT_DIR / name)


if __name__ == "__main__":
    main()
