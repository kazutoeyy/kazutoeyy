"""Extracts the letter shapes the page uses into glyphs.json, so the weekly job needs no font.   python scripts/glyphs.py CascadiaMono.ttf

Cascadia Mono, copyright Microsoft, SIL Open Font License 1.1: https://github.com/microsoft/cascadia-code
"""
import json
import sys
from pathlib import Path

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.basePen import decomposeQuadraticSegment
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

CHARS = [chr(c) for c in range(32, 127)] + list("“”’·–—×")
out = {}
for weight in (300, 400, 700):
    font = instantiateVariableFont(TTFont(sys.argv[1]), {"wght": weight})
    glyphs, cmap, em = font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm
    out[str(weight)] = shapes = {}
    for ch in CHARS:
        pen = DecomposingRecordingPen(glyphs)
        glyphs[cmap[ord(ch)]].draw(pen)
        d = []  # flat list of M/L/Q commands in 1/1000 em, y down
        for op, pts in pen.value:
            if op == "qCurveTo":
                d += [["Q", *(v for p in seg for v in p)] for seg in decomposeQuadraticSegment(pts)]
            elif op in ("moveTo", "lineTo"):
                d.append([op[0].upper(), *pts[0]])
            else:
                d.append(["Z"])
        shapes[ch] = [[c[0], *(round(v * 1000 / em * (1 if i % 2 == 0 else -1)) for i, v in enumerate(c[1:]))] for c in d]
    out["advance"] = round(font["hmtx"][cmap[65]][0] * 1000 / em)
    out["cap"] = round(font["OS/2"].sCapHeight * 1000 / em)
Path(__file__).with_name("glyphs.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(out["advance"], out["cap"])
