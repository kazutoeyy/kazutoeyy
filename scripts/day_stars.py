"""Draws one star per day on the sleeping-cat loop. Needs only numpy and Pillow: no Blender, no GPU.

    from day_stars import build
    build("plates.webp", "stars.json", counts, "sleep.webp", "sleep-poster.webp")

plates.webp is the loop without day stars. stars.json holds 366 {"x", "y", "size"} in pixels, oldest day first, today last.
counts holds the 366 contribution counts in the same order. The same input always gives the same files (for one Pillow version).
"""
import io, json, struct
import numpy as np
from PIL import Image

DAYS, LIMIT = 366, 645_000
QUIET, WARM, HOT = np.array([.82, .56, .40]), np.array([1, .55, .20]), np.array([1, .90, .74])      # dust, halo, core


def build(plates_path, stars_path, counts, out_path, poster_path, limit=LIMIT):
    """Write the animated WebP (best quality that fits in limit bytes) and a still poster. Returns (quality, bytes)."""
    with open(stars_path, encoding="utf8") as f: stars = json.load(f)
    if len(stars) != DAYS: raise ValueError(f"{stars_path}: expected {DAYS} stars, got {len(stars)}")
    if len(counts) != DAYS: raise ValueError(f"expected {DAYS} counts, oldest first, got {len(counts)}")
    bad = [(i, n) for i, n in enumerate(counts) if isinstance(n, bool) or not isinstance(n, (int, np.integer)) or n < 0]
    if bad: raise ValueError(f"counts must be whole numbers >= 0; day {bad[0][0]} is {bad[0][1]!r}")
    im = Image.open(plates_path); n = getattr(im, "n_frames", 1); frames = []
    if n < 2: raise ValueError(f"{plates_path}: not an animation")
    lights = [_light(s, c, im.size) for s, c in zip(stars, counts)]; g = np.random.default_rng(1); turns, phase = g.integers(1, 4, DAYS), g.random(DAYS)      # whole turns per loop: seamless
    for f in range(n):
        im.seek(f); img = np.asarray(im.convert("RGB"), np.float32) / 255; ms = im.info["duration"]; light = np.zeros_like(img)
        for (at, patch), c, k, p in zip(lights, counts, turns, phase): light[at] += patch * (1 + (.20 if c else .14) * np.sin(2 * np.pi * (k * f / n + p)))
        frames.append(((1 - (1 - img) * np.exp(-1.3 * light)) * 255 + .5).clip(0, 255).astype(np.uint8))
    lo, hi, best = 20, 90, None                                          # bisect the quality
    while lo <= hi:
        q = (lo + hi) // 2; data = encode(frames, q, ms)
        if len(data) <= limit: best, lo = (q, data), q + 1
        else: hi = q - 1
    if best is None: raise ValueError(f"cannot fit the loop in {limit} bytes")
    with open(out_path, "wb") as f: f.write(best[1])
    Image.fromarray(frames[0]).save(poster_path, "WEBP", quality=90, method=6); return best[0], len(best[1])


def _light(star, count, size):
    """(where, what) one star adds. A quiet day is a small steady grain; an active day has a white core and a warm halo that grow with the count."""
    k = min(count, 8) ** .5; r = 12 if count else 4; x, y = star["x"], star["y"]; x0, y0 = int(x) - r, int(y) - r
    if not (0 <= x < size[0] and 0 <= y < size[1]): raise ValueError(f"star at {x}, {y} is outside the picture")
    yy, xx = np.mgrid[max(y0, 0):min(y0 + 2 * r + 1, size[1]), max(x0, 0):min(x0 + 2 * r + 1, size[0])]; q = (xx - x) ** 2 + (yy - y) ** 2
    dot = lambda sigma, gain, col: gain * np.exp(-q / (2 * sigma ** 2))[..., None] * col
    what = dot(.72 + .38 * k, .75 + .40 * k, HOT) + dot(1.6 + .75 * k, .14 + .14 * k, WARM) if count else dot(.62 + .28 * star["size"], .55 + .20 * star["size"], QUIET)
    return np.s_[yy[0, 0]:yy[-1, 0] + 1, xx[0, 0]:xx[0, -1] + 1], what


def _chunk(tag, data):
    return tag + struct.pack("<I", len(data)) + data + b"\0" * (len(data) % 2)


def encode(frames, q, ms, still=82):
    """Endless animated WebP. The first picture is complete, with the calm sky at high quality; the others bring only the blocks where
    something moves, blended in softly, so the sky's fine grain is paid for once and never shimmers.
    Stills wrapped by hand, because Pillow's animation encoder needs 15 times as long for the same bytes."""
    h, w = frames[0].shape[:2]; u24 = lambda v: struct.pack("<I", int(v))[:3]; size = u24(w - 1) + u24(h - 1); assert h % 8 == w % 8 == 0
    span = (np.max(frames, 0).astype(np.float32) - np.min(frames, 0)).max(-1).reshape(h // 8, 8, w // 8, 8).mean((1, 3)); core = np.pad(span > 9, 1); near = core.copy()
    for a in (0, 1): near |= np.roll(near, 1, a) | np.roll(near, -1, a)
    core, near = core[1:-1, 1:-1], near[1:-1, 1:-1]; soft = np.asarray(Image.fromarray(core.astype(np.float32)).resize((w, h), Image.BILINEAR))[..., None]; on = near.repeat(8, 0).repeat(8, 1)
    keep = np.pad(near, 2)                                               # unseen blocks go flat, but not next to seen ones: compression would draw the edge
    for a in (0, 1): keep |= np.roll(keep, 1, a) | np.roll(keep, -1, a)
    keep = keep[2:-2, 2:-2].repeat(8, 0).repeat(8, 1)[..., None]; flat = frames[0].reshape(h // 8, 8, w // 8, 8, 3).mean((1, 3)).repeat(8, 0).repeat(8, 1)
    calm = frames[0].astype(np.float32); out = b""; mask = _still(np.dstack([frames[0], on * np.uint8(255)]), 0); mask = mask[mask.index(b"ALPH"):]; mask = mask[:8 + struct.unpack("<I", mask[4:8])[0]]; mask += b"\0" * (len(mask) % 2)      # one mask serves all frames
    for i, rgb in enumerate(frames):
        rgb = (calm + soft * (rgb - calm) + .5).astype(np.uint8)
        if i == 0: rgb = np.where(on[..., None], np.asarray(Image.open(io.BytesIO(_still(rgb, q))).convert("RGB")), rgb)      # what moves starts no sharper than it goes on
        d = _still(rgb, still) if i == 0 else _still(np.where(keep, rgb, flat).astype(np.uint8), q); p = 12
        while d[p:p + 4] != b"VP8 ": p += 8 + struct.unpack("<I", d[p + 4:p + 8])[0] + d[p + 4] % 2           # skip to the picture itself
        out += _chunk(b"ANMF", bytes(6) + size + u24(ms) + (b"\0" + mask if i else b"\2") + d[p:])                                 # 2 = replace, 0 = blend
    body = b"WEBP" + _chunk(b"VP8X", b"\x12\0\0\0" + size) + _chunk(b"ANIM", bytes(6)) + out                               # animation with alpha; loop count 0 = endless
    return b"RIFF" + struct.pack("<I", len(body)) + body


def _still(rgb, q):
    b = io.BytesIO(); Image.fromarray(rgb).save(b, "WEBP", quality=q, method=6); return b.getvalue()
