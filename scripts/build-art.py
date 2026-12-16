#!/usr/bin/env python3
import json
from pathlib import Path
from statistics import median

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "art" / "tsuka-store.png"
OUT_DIR = ROOT / "assets" / "store"
README = ROOT / "README.md"

GRID_W, GRID_H = 414, 422
SCALE = 3
FULL_W = GRID_W * SCALE
FULL_H = GRID_H * SCALE
DISPLAY_PERCENT = 70

HOME = "https://www.amatsuka.cn"
COUNTER_URL = "https://count.getloli.com/@wsyzxjn?theme=nixietube-1&amp;padding=6&amp;darkmode=0"

REPOS = {
    "uulink": "https://github.com/wsyzxjn/uulink",
    "fscrypt-studio": "https://github.com/wsyzxjn/fscrypt-studio",
    "biliskip": "https://github.com/wsyzxjn/biliskip",
    "maimai": "https://github.com/wsyzxjn/maimai",
}

TAGS = {
    "web": ("WEB", HOME),
    "blog": ("BLOG", "https://blog.amatsuka.net"),
    "lab": ("LAB · @TsukaStore", "https://github.com/TsukaStore"),
    "rhythm": ("RHYTHM · @Lxns-Network", "https://github.com/Lxns-Network"),
}

LABELS = {
    "uulink": {"erase": (297, 225, 312, 233), "text": (299, 226), "limit": 312},
    "fscrypt-studio": {"erase": (378, 225, 391, 233), "text": (379, 226), "limit": 390},
    "biliskip": {"erase": (297, 304, 314, 312), "text": (299, 305), "limit": 313},
    "maimai": {"erase": (370, 304, 388, 312), "text": (372, 305), "limit": 387},
}

COUNTER_SLOT = (184.25, 170, 239.75, 188)


def home(x0, x1):
    return {"x": (x0, x1), "kind": "home"}


def tag(key):
    return {"x": (189, 237), "kind": "tag", "key": key}


def cubby(x0, x1, repo, label=False):
    return {"x": (x0, x1), "kind": "label" if label else "repo", "key": repo}


BANDS = [
    ((0, 170), [home(0, 414)]),
    ((170, 188), [
        home(0, COUNTER_SLOT[0]),
        {"x": (COUNTER_SLOT[0], COUNTER_SLOT[2]), "kind": "counter"},
        home(COUNTER_SLOT[2], 251),
        cubby(251, 323, "uulink"),
        cubby(323, 414, "fscrypt-studio"),
    ]),
    ((188, 221), [home(0, 189), tag("web"), home(237, 251), cubby(251, 323, "uulink"), cubby(323, 414, "fscrypt-studio")]),
    ((221, 240), [home(0, 189), tag("blog"), home(237, 251), cubby(251, 323, "uulink", True), cubby(323, 414, "fscrypt-studio", True)]),
    ((240, 260), [home(0, 189), tag("lab"), home(237, 251), cubby(251, 323, "biliskip"), cubby(323, 414, "maimai")]),
    ((260, 281), [home(0, 189), tag("rhythm"), home(237, 251), cubby(251, 323, "biliskip"), cubby(323, 414, "maimai")]),
    ((281, 320), [home(0, 251), cubby(251, 323, "biliskip", True), cubby(323, 414, "maimai", True)]),
    ((320, 422), [home(0, 414)]),
]


def prepare(src):
    src = src.convert("RGB")
    canvas = Image.new("RGB", (FULL_W, FULL_H))
    canvas.paste(src.crop((0, 0, FULL_W, min(src.height, FULL_H))), (0, 0))
    for y in range(src.height, FULL_H):
        canvas.paste(canvas.crop((0, src.height - 1, FULL_W, src.height)), (0, y))
    return canvas


def scaled(box):
    return tuple(v * SCALE for v in box)


def lift_column(full):
    full.paste(full.crop(scaled((173, 166, 250, 300))), scaled((173, 156)))
    full.paste(full.crop(scaled((173, 291, 250, 300))), scaled((173, 290)))


def extend_socks(full):
    px = full.load()
    sock = [px[x, y] for x in range(250, 266) for y in range(1010, 1030)]
    fill = tuple(int(median(c[i] for c in sock)) for i in range(3))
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


def luminance(rgb):
    return 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]


def erase_labels(full):
    px = full.load()
    ink = []
    for spec in LABELS.values():
        x0, y0, x1, y1 = scaled(spec["erase"])
        for y in range(y0, y1):
            row = [px[x, y] for x in range(x0, x1)]
            ink += [c for c in row if luminance(c) < 90]
            paper = [c for c in row if luminance(c) >= 185] or row
            fill = tuple(int(median(c[i] for c in paper)) for i in range(3))
            for x in range(x0, x1):
                px[x, y] = fill
    return "#%02x%02x%02x" % tuple(int(median(c[i] for c in ink)) for i in range(3))


def frame_counter(full):
    draw = ImageDraw.Draw(full)
    x0, y0, x1, y1 = (round(v * SCALE) for v in COUNTER_SLOT)
    draw.rectangle((x0 - SCALE, y0 - SCALE, x1 + SCALE - 1, y1 + SCALE - 1), fill=(38, 28, 30))
    draw.rectangle((x0 - SCALE, y0 - SCALE, x1 + SCALE - 1, y0 - SCALE + 1), fill=(24, 17, 19))


def slice_name(band_index, cell_index, cell):
    suffix = cell.get("key", cell["kind"])
    return f"r{band_index + 1}-{cell_index + 1}-{suffix}"


def percent(width_px):
    return f"{int(width_px * DISPLAY_PERCENT * 10**6 / FULL_W) / 10**6:.6f}".rstrip("0").rstrip(".") + "%"


def link_for(cell):
    if cell["kind"] == "tag":
        return TAGS[cell["key"]][1], TAGS[cell["key"]][0]
    if cell["kind"] in ("repo", "label"):
        return REPOS[cell["key"]], cell["key"]
    if cell["kind"] == "counter":
        return HOME, "VISITORS"
    return HOME, "TSUKA STORE"


def build():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for stale in OUT_DIR.glob("r*-*.png"):
        stale.unlink()

    full = prepare(Image.open(SOURCE))
    lift_column(full)
    extend_socks(full)
    ink = erase_labels(full)
    frame_counter(full)

    labels = {}
    rows = []
    for band_index, ((y0, y1), cells) in enumerate(BANDS):
        top, bottom = y0 * SCALE, y1 * SCALE
        parts = []
        for cell_index, cell in enumerate(cells):
            left, right = round(cell["x"][0] * SCALE), round(cell["x"][1] * SCALE)
            width = percent(right - left)
            href, alt = link_for(cell)
            name = slice_name(band_index, cell_index, cell)
            if cell["kind"] == "counter":
                src = COUNTER_URL
            else:
                full.crop((left, top, right, bottom)).save(OUT_DIR / f"{name}.png", optimize=True)
                src = f"./assets/store/{name}.png"
            if cell["kind"] == "label":
                spec = LABELS[cell["key"]]
                full.crop((left - SCALE, top - SCALE, right + SCALE, bottom + SCALE)).save(
                    OUT_DIR / f"{name}.png", optimize=True
                )
                labels[cell["key"]] = {
                    "base": f"{name}.png",
                    "svg": f"{name}.svg",
                    "width": right - left,
                    "height": bottom - top,
                    "bleed": SCALE,
                    "textX": spec["text"][0] * SCALE - left,
                    "textY": spec["text"][1] * SCALE - top,
                    "limitX": spec["limit"] * SCALE - left,
                    "ink": ink,
                }
                src = f"./assets/store/{name}.svg"
            parts.append(f'<a href="{href}"><img src="{src}" alt="{alt}" width="{width}" align="top" /></a>')
        rows.append("".join(parts) + "<br />")

    (OUT_DIR / "labels.json").write_text(json.dumps(labels, indent=2) + "\n")
    README.write_text('<div align="center">\n' + "\n".join(rows) + "\n</div>\n")


if __name__ == "__main__":
    build()
