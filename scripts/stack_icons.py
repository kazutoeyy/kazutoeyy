"""Rebuilds assets/stack/*.svg: Devicon logos (MIT), and Node.js from Simple Icons (CC0), in the page's ember colour.   python scripts/stack_icons.py"""
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

SRC = "https://raw.githubusercontent.com/devicons/devicon/32fe1d3b3f36ad11f90ab94f7db59738139c2bf6/"
NODE = "https://raw.githubusercontent.com/simple-icons/simple-icons/bdb4f106a53f2468024038146b41b590200caa87/icons/nodedotjs.svg"  # Devicon's has no "JS" and is hard to recognise
OUT = Path(__file__).resolve().parent.parent / "assets" / "stack"
EMBER = "#cf6a22"  # at least 3:1 against GitHub's light and dark page
ICONS = ["java/java-plain", "spring/spring-original", "csharp/csharp-plain", "dotnetcore/dotnetcore-plain",
         "nextjs/nextjs-plain", "typescript/typescript-plain", "react/react-original",
         "microsoftsqlserver/microsoftsqlserver-plain", "redis/redis-plain"]


def get(path):
    with urllib.request.urlopen(path, timeout=30) as r:
        return r.read().decode("utf-8")


def ember(svg, box=128):
    svg = re.sub(r'\sfill="#[0-9a-fA-F]{3,6}"', "", svg).replace("<svg ", f'<svg fill="{EMBER}" ', 1).strip() + "\n"
    svg, n = re.subn(rf'viewBox="0 0 {box} {box}"', f'viewBox="{-box / 12:.3g} {-box / 12:.3g} {box * 7 / 6:.4g} {box * 7 / 6:.4g}"', svg)  # built-in margin, so wrapped rows never touch
    if n != 1:
        raise ValueError("unexpected viewBox")
    ET.fromstring(svg)  # must stay valid XML
    if re.search(r"<script|<image|href=|\son\w+=|<style", svg):
        raise ValueError("unexpected content in a logo")
    return svg


if __name__ == "__main__":
    files = {i.split("/")[0] + ".svg": ember(get(f"{SRC}icons/{i}.svg")) for i in ICONS}  # fetch everything first, so a failure keeps the old set
    files["nodejs.svg"] = ember(get(NODE), 24)
    files["LICENSE"] = get(SRC + "LICENSE")
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (OUT / name).write_text(text, encoding="utf-8", newline="\n")
