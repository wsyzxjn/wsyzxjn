#!/usr/bin/env python3
import json
import re
from pathlib import Path
from statistics import median

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "art" / "tsuka-store.png"
BOARD_SOURCE = ROOT / "art" / "visitors-board.png"
OUT_DIR = ROOT / "assets" / "store"
README = ROOT / "README.md"
PIXEL_FONT = ROOT / "scripts" / "pixel-font.mjs"

GRID_W, GRID_H = 414, 422
SCALE = 3
FULL_W = GRID_W * SCALE
FULL_H = GRID_H * SCALE
DISPLAY_PERCENT = 80
BLEED = SCALE

HOME = "https://www.amatsuka.cn"
REPO_LIST = "https://github.com/wsyzxjn?tab=repositories"
COUNTER_URL = "https://count.getloli.com/@wsyzxjn?theme=nixietube-1&amp;padding=6&amp;darkmode=0"
COUNTER_DIGIT = (76, 148)
COUNTER_DIGITS = 6

VISITORS = {
    "percent": 70,
    "width": 1000,
    "window": (440, 292, 1338, 568),
    "slot": (312, 537),
    "title": ("VISITORS", 892, 122, 8),
    "ink": (74, 40, 30),
}

REPOS = {
    "uulink": "https://github.com/wsyzxjn/uulink",
    "fscrypt-studio": "https://github.com/wsyzxjn/fscrypt-studio",
    "biliskip": "https://github.com/wsyzxjn/biliskip",
    "maimai": "https://github.com/wsyzxjn/maimai",
}

LABELS = {
    "uulink": {"erase": (297, 225, 312, 233), "text": (299, 226), "limit": 312},
    "fscrypt-studio": {"erase": (378, 225, 391, 233), "text": (379, 226), "limit": 390},
    "biliskip": {"erase": (297, 304, 314, 312), "text": (299, 305), "limit": 313},
    "maimai": {"erase": (370, 304, 388, 312), "text": (372, 305), "limit": 387},
}

BOARD_ERASE = {"x": (556, 717), "text_x": (572, 700), "text_top": 478, "window_top": 509, "bottom": 562}
BOARD_TEXT = ("OPEN", 636, 521, 6)

CHALK_ERASE = (197, 328.5, 243, 351)

EYES = [
    {"box": (197, 777, 234, 809), "line": [(202, 795), (209, 799), (216, 800), (223, 798), (229, 794)], "flick": [(203, 795), (199, 791)]},
    {"box": (250, 788, 289, 820), "line": [(256, 805), (263, 809), (270, 810), (277, 808), (283, 803)], "flick": [(282, 804), (287, 800)]},
]

LAMPS = [(856, 498, 7.0, 0.0), (1080, 498, 9.0, -2.6), (860, 733, 11.0, -5.1), (1078, 733, 13.0, -8.3)]


def home(x0, x1):
    return {"x": (x0, x1), "kind": "home"}


def cubby(x0, x1, repo):
    return {"x": (x0, x1), "kind": "repo", "key": repo}


BANDS = [
    ((0, 150), [home(0, 414)]),
    ((150, 240), [home(0, 251), cubby(251, 323, "uulink"), cubby(323, 414, "fscrypt-studio")]),
    ((240, 320), [home(0, 251), cubby(251, 323, "biliskip"), cubby(323, 414, "maimai")]),
    ((320, 422), [home(0, 195), {"x": (195, 247), "kind": "chalk"}, home(247, 414)]),
]


def prepare(src):
    src = src.convert("RGB")
    canvas = Image.new("RGB", (FULL_W, FULL_H))
    canvas.paste(src.crop((0, 0, FULL_W, min(src.height, FULL_H))), (0, 0))
    for y in range(src.height, FULL_H):
        canvas.paste(canvas.crop((0, src.height - 1, FULL_W, src.height)), (0, y))
    return canvas


def scaled(box):
    return tuple(round(v * SCALE) for v in box)


def luminance(rgb):
    return 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]


def median_color(colors):
    return tuple(int(median(c[i] for c in colors)) for i in range(3))


def lift_column(full):
    full.paste(full.crop(scaled((173, 166, 250, 300))), scaled((173, 156)))
    full.paste(full.crop(scaled((173, 291, 250, 300))), scaled((173, 290)))


def extend_socks(full):
    px = full.load()
    fill = median_color([px[x, y] for x in range(250, 266) for y in range(1010, 1030)])
    hem = tuple(max(0, v - 22) for v in fill)
    (hx0, hy0), (hx1, hy1) = (205, 1008), (246, 999)

    def edge(x):
        return hy0 + (hy1 - hy0) * (x - hx0) / (hx1 - hx0)

    def skin(x, y):
        r, g, b = px[x, y]
        return r - b > 12 and luminance((r, g, b)) > 70

    seen, stack = set(), [(225, 1020)]
    while stack:
        x, y = stack.pop()
        if (x, y) in seen or not (hx0 <= x <= hx1 and edge(x) <= y < 1036) or not skin(x, y):
            continue
        seen.add((x, y))
        stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    for x, y in seen:
        px[x, y] = hem if y - edge(x) < 2 else fill


def erase_labels(full):
    px = full.load()
    ink = []
    for spec in LABELS.values():
        x0, y0, x1, y1 = scaled(spec["erase"])
        for y in range(y0, y1):
            row = [px[x, y] for x in range(x0, x1)]
            ink += [c for c in row if luminance(c) < 90]
            paper = [c for c in row if luminance(c) >= 185] or row
            fill = median_color(paper)
            for x in range(x0, x1):
                px[x, y] = fill
    return "#%02x%02x%02x" % median_color(ink)


def erase_chalk(full):
    px = full.load()
    x0, y0, x1, y1 = scaled(CHALK_ERASE)
    board = median_color([px[x, y] for x in range(x0, x1) for y in range(y0, y1) if luminance(px[x, y]) < 80])
    limit = luminance(board) + 6
    for y in range(y0, y1):
        for x in range(x0, x1):
            if luminance(px[x, y]) > limit:
                px[x, y] = board


def pixel_font():
    source = PIXEL_FONT.read_text()
    return {
        char: [row for row in re.findall(r"'([01]{5})'", rows)]
        for char, rows in re.findall(r"'(.)': \[([^\]]*)\]", source)
    }


def open_board(full, ink):
    px = full.load()
    spec = BOARD_ERASE
    bottom = spec["bottom"]
    for x in range(*spec["x"]):
        top = spec["text_top"] if spec["text_x"][0] <= x < spec["text_x"][1] else spec["window_top"]
        upper, lower = px[x, top - 1], px[x, bottom]
        for y in range(top, bottom):
            t = (y - top + 1) / (bottom - top + 1)
            px[x, y] = tuple(round(upper[i] * (1 - t) + lower[i] * t) for i in range(3))
    text, cx, cy, dot = BOARD_TEXT
    glyphs = pixel_font()
    width = (len(text) * 6 - 1) * dot
    left, top = cx - width // 2, cy - 7 * dot // 2
    draw = ImageDraw.Draw(full)
    for index, char in enumerate(text):
        for row, bits in enumerate(glyphs[char]):
            for col, bit in enumerate(bits):
                if bit == "1":
                    x = left + (index * 6 + col) * dot
                    y = top + row * dot
                    draw.rectangle((x, y, x + dot - 1, y + dot - 1), fill=ink)


def closed_eyes(full):
    painted = full.copy()
    px = painted.load()
    mask = Image.new("L", full.size, 0)
    skin = median_color([full.getpixel((x, y)) for x in range(236, 248) for y in range(798, 812)])
    for eye in EYES:
        x0, y0, x1, y1 = eye["box"]
        cheek = median_color([
            c for c in (full.getpixel((x, y)) for x in range(x0 + 4, x1 - 4) for y in range(y1 + 1, y1 + 8))
            if c[0] > 200 and luminance(c) > 150
        ])
        lid = tuple(round((skin[i] + cheek[i]) / 2 * 0.98) for i in range(3))
        for y in range(y0, y1):
            t = (y - y0) / (y1 - y0)
            color = tuple(round(lid[i] * (1 - t) + cheek[i] * t) for i in range(3))
            for x in range(x0, x1):
                px[x, y] = color
        ImageDraw.Draw(mask).rounded_rectangle((x0 + 1, y0 + 1, x1 - 2, y1 - 3), radius=6, fill=255)
    closed = Image.composite(painted, full, mask.filter(ImageFilter.GaussianBlur(2.5)))
    draw = ImageDraw.Draw(closed)
    for eye in EYES:
        draw.line(eye["line"], fill=(74, 40, 46), width=3, joint="curve")
        draw.line(eye["flick"], fill=(74, 40, 46), width=2)
    left = min(e["box"][0] for e in EYES)
    top = min(e["box"][1] for e in EYES)
    right = max(e["box"][2] for e in EYES)
    bottom = max(e["box"][3] for e in EYES)
    closed.crop((left, top, right, bottom)).save(OUT_DIR / "fx-blink.png", optimize=True)
    return {"type": "blink", "file": "fx-blink.png", "x": left, "y": top, "w": right - left, "h": bottom - top}


def grid_box(x0, y0, x1, y1):
    return (x0 / SCALE, y0 / SCALE, x1 / SCALE, y1 / SCALE)


def overlays(ink, blink):
    result = {
        "particles": {"type": "particles", "box": (0, 0, GRID_W, 150), "area": [0, 0, FULL_W, 450], "tree": [10, 10, 500, 190]},
        "lantern": {"type": "lantern", "box": (-4, 152, 57, 204), "cx": 80, "cy": 533, "rx": 90, "ry": 78, "core": [80, 532, 40, 52]},
        "zzz": {"type": "zzz", "box": (135, 289, 154, 320), "x": 408, "y": 930, "dx": 36, "dy": -60},
        "chalk": {"type": "chalk", "box": CHALK_ERASE, "cx": 664, "top": 987, "bottom": 1053, "width": 144},
        "blink": {**blink, "box": grid_box(blink["x"], blink["y"], blink["x"] + blink["w"], blink["y"] + blink["h"])},
    }
    for index, (x, y, period, delay) in enumerate(LAMPS):
        glow = {"cx": x, "cy": y + 38, "rx": 100, "ry": 70}
        result[f"lamp-{index + 1}"] = {
            "type": "lamp",
            "box": grid_box(x - 100, y - 6, x + 100, glow["cy"] + glow["ry"]),
            "fixture": [x - 22, y - 5, 44, 9],
            "glow": glow,
            "period": period,
            "delay": delay,
        }
    for name, spec in LABELS.items():
        result[f"label-{name}"] = {
            "type": "label",
            "repo": name,
            "box": spec["erase"],
            "x": spec["text"][0] * SCALE,
            "y": spec["text"][1] * SCALE,
            "limit": spec["limit"] * SCALE,
            "ink": ink,
        }
    return result


def intersects(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def slice_name(band_index, cell_index, cell):
    suffix = cell.get("key", cell["kind"])
    return f"r{band_index + 1}-{cell_index + 1}-{suffix}"


def percent(width_px):
    return f"{int(width_px * DISPLAY_PERCENT * 10**6 / FULL_W) / 10**6:.6f}".rstrip("0").rstrip(".") + "%"


def link_for(cell):
    if cell["kind"] == "repo":
        return REPOS[cell["key"]], cell["key"]
    if cell["kind"] == "chalk":
        return REPO_LIST, "NOW BREWING"
    return HOME, "TSUKA STORE"


def build_visitors():
    spec = VISITORS
    board = Image.open(BOARD_SOURCE).convert("RGBA")
    alpha = board.getchannel("A").point(lambda value: 255 if value >= 128 else 0)
    board.putalpha(alpha)
    draw = ImageDraw.Draw(board)
    x0, y0, x1, y1 = spec["window"]
    for y in range(y0, y1):
        for x in range(x0, x1):
            r, g, b, a = board.getpixel((x, y))
            if a == 0 or luminance((r, g, b)) < 40:
                board.putpixel((x, y), (min(r, 26), min(g, 16), min(b, 12), 255))
    text, cx, cy, dot = spec["title"]
    glyphs = pixel_font()
    left = cx - (len(text) * 6 - 1) * dot // 2
    top = cy - 7 * dot // 2
    for index, char in enumerate(text):
        for row, bits in enumerate(glyphs[char]):
            for col, bit in enumerate(bits):
                if bit == "1":
                    x = left + (index * 6 + col) * dot
                    y = top + row * dot
                    draw.rectangle((x, y, x + dot - 1, y + dot - 1), fill=spec["ink"])

    box = board.getchannel("A").getbbox()
    board = board.crop(box)
    scale = spec["width"] / board.width
    board = board.resize((spec["width"], round(board.height * scale)), Image.LANCZOS)
    slot_top = round((spec["slot"][0] - box[1]) * scale)
    slot_bottom = round((spec["slot"][1] - box[1]) * scale)
    slot_height = slot_bottom - slot_top
    slot_width = slot_height * COUNTER_DIGIT[0] * COUNTER_DIGITS / COUNTER_DIGIT[1]
    center = ((x0 + x1) / 2 - box[0]) * scale
    slot_left = round(center - slot_width / 2)
    slot_right = slot_left + slot_width
    full_width = board.width

    def width_of(pixels):
        value = pixels * spec["percent"] / full_width
        return f"{value:.6f}".rstrip("0").rstrip(".") + "%"

    def piece(name, crop, pixels):
        board.crop(crop).save(OUT_DIR / f"{name}.png", optimize=True)
        return f'<a href="{HOME}"><img src="./assets/store/{name}.png" alt="VISITORS" width="{width_of(pixels)}" align="top" /></a>'

    top = piece("v1-top", (0, 0, full_width, slot_top), full_width)
    left = piece("v2-left", (0, slot_top, slot_left, slot_bottom), slot_left)
    counter = f'<a href="{HOME}"><img src="{COUNTER_URL}" alt="VISITORS" width="{width_of(slot_width)}" align="top" /></a>'
    right = piece("v2-right", (round(slot_right), slot_top, full_width, slot_bottom), full_width - slot_right)
    bottom = piece("v3-bottom", (0, slot_bottom, full_width, board.height), full_width)
    return [top + "<br />", left + counter + right + "<br />", bottom]


def build():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for stale in [*OUT_DIR.glob("r*-*.png"), *OUT_DIR.glob("r*-*.svg"), *OUT_DIR.glob("v*-*.png"), *OUT_DIR.glob("*.json")]:
        stale.unlink()

    full = prepare(Image.open(SOURCE))
    lift_column(full)
    extend_socks(full)
    ink = erase_labels(full)
    erase_chalk(full)
    open_board(full, ink)
    fx = overlays(ink, closed_eyes(full))

    slices = []
    rows = []
    for band_index, ((y0, y1), cells) in enumerate(BANDS):
        top, bottom = y0 * SCALE, y1 * SCALE
        parts = []
        for cell_index, cell in enumerate(cells):
            left, right = round(cell["x"][0] * SCALE), round(cell["x"][1] * SCALE)
            href, alt = link_for(cell)
            name = slice_name(band_index, cell_index, cell)
            hits = [key for key, spec in fx.items() if intersects((cell["x"][0], y0, cell["x"][1], y1), spec["box"])]
            if hits:
                full.crop((left - BLEED, top - BLEED, right + BLEED, bottom + BLEED)).save(OUT_DIR / f"{name}.png", optimize=True)
                slices.append({
                    "svg": f"{name}.svg",
                    "base": f"{name}.png",
                    "alt": alt,
                    "left": left,
                    "top": top,
                    "width": right - left,
                    "height": bottom - top,
                    "bleed": BLEED,
                    "overlays": hits,
                })
                src = f"./assets/store/{name}.svg"
            else:
                full.crop((left, top, right, bottom)).save(OUT_DIR / f"{name}.png", optimize=True)
                src = f"./assets/store/{name}.png"
            parts.append(f'<a href="{href}"><img src="{src}" alt="{alt}" width="{percent(right - left)}" align="top" /></a>')
        rows.append("".join(parts) + "<br />")

    for spec in fx.values():
        spec.pop("box")
    manifest = {"slices": slices, "overlays": fx}
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    README.write_text('<div align="center">\n' + "\n".join([*rows, "<br />", *build_visitors()]) + "\n</div>\n")


if __name__ == "__main__":
    build()
