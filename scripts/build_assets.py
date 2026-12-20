"""Generate light/dark Modern Studio SVG assets for the fbrandao2k GitHub profile.

Uses Plus Jakarta Sans and Inter (SIL OFL 1.1) shaped via HarfBuzz and converted
to vector <path> outlines with fontTools so typography renders identically across
all operating systems and browsers on GitHub.

Usage:
    python scripts/build_assets.py
"""

from __future__ import annotations

import io
import os
import re
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
import uharfbuzz as hb

REPO_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = REPO_ROOT / "assets"
FONT_CACHE_DIR = Path(tempfile.gettempdir()) / "fbrandao2k-profile-fonts"

FONT_URLS = {
    "PlusJakartaSans.ttf": (
        "https://raw.githubusercontent.com/google/fonts/main/ofl/"
        "plusjakartasans/PlusJakartaSans%5Bwght%5D.ttf"
    ),
    "Inter.ttf": (
        "https://raw.githubusercontent.com/google/fonts/main/ofl/"
        "inter/Inter%5Bopsz%2Cwght%5D.ttf"
    ),
}

THEMES = {
    "dark": {
        "accent": "#3ee0bd",
        "accent_soft": "#28b89a",
        "title": "#f0f4f8",
        "subtitle": "#8b949e",
        "grad_start": "#152729",
        "grad_end": "#111921",
        "mono_stroke": "#285e56",
        "mono_ink": "#3ee0bd",
        "btn_bg": "#141b23",
        "btn_stroke": "#2b3440",
        "btn_text": "#e6edf3",
        "pill_bg": "#141b23",
        "pill_stroke": "#28323e",
        "pill_text": "#dce3ea",
        "rule": "#232c37",
        "dots": {
            "Python": "#58a6ff",
            "JavaScript": "#e3b341",
            "TypeScript": "#4f9cf9",
            "React": "#56d4dd",
            "Node.js": "#57ab5a",
            "Java": "#e07a5f",
            "VBA": "#a78bfa",
            "MATLAB": "#f0883e",
            "LISP": "#3ee0bd",
        },
    },
    "light": {
        "accent": "#0d8a72",
        "accent_soft": "#0f9f84",
        "title": "#111827",
        "subtitle": "#57606a",
        "grad_start": "#e9fbf7",
        "grad_end": "#f4f8fa",
        "mono_stroke": "#a7e3d6",
        "mono_ink": "#0a6b58",
        "btn_bg": "#f6f8fa",
        "btn_stroke": "#d0d7de",
        "btn_text": "#1f2328",
        "pill_bg": "#f6f8fa",
        "pill_stroke": "#d8dee4",
        "pill_text": "#24292f",
        "rule": "#dde3e9",
        "dots": {
            "Python": "#2b6cb0",
            "JavaScript": "#b7791f",
            "TypeScript": "#2563eb",
            "React": "#0891b2",
            "Node.js": "#2f855a",
            "Java": "#c05621",
            "VBA": "#6d28d9",
            "MATLAB": "#c2410c",
            "LISP": "#0d8a72",
        },
    },
}

NAME = "Felipe da Silva Brandão"
EYEBROW = "CIVIL ENGINEER · ENGINEERING SOFTWARE · APPLIED AI"
SUBTITLE = "Digital Twins, BIM/GIS/FEM, Agentic Workflows, and Computer Vision"

BUTTONS = [
    (
        "portfolio",
        "Portfolio",
        '<circle cx="12" cy="12" r="9.5"/>'
        '<path d="M2.5 12h19"/>'
        '<path d="M12 2.5a14.5 14.5 0 0 1 3.8 9.5 14.5 14.5 0 0 1-3.8 9.5 14.5 14.5 0 0 1-3.8-9.5 14.5 14.5 0 0 1 3.8-9.5z"/>',
    ),
    (
        "linkedin",
        "LinkedIn",
        '<path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-4 0v7h-4v-7a6 6 0 0 1 6-6z"/>'
        '<rect x="2" y="9" width="4" height="12"/>'
        '<circle cx="4" cy="4" r="2"/>',
    ),
    (
        "scholar",
        "Google Scholar",
        '<path d="M22 10v6M2 10l10-5 10 5-10 5z"/>'
        '<path d="M6 12v5c3 3 9 3 12 0v-5"/>',
    ),
    (
        "youtube",
        "YouTube",
        '<rect x="2" y="5" width="20" height="14" rx="4"/>'
        '<polygon points="10 9 15.5 12 10 15" fill="currentColor" stroke="none"/>',
    ),
    (
        "email",
        "Email",
        '<rect x="2" y="4" width="20" height="16" rx="2"/>'
        '<path d="m22 7-10 6L2 7"/>',
    ),
]

STACK_ITEMS = [
    "Python",
    "JavaScript",
    "TypeScript",
    "React",
    "Node.js",
    "Java",
    "VBA",
    "MATLAB",
    "LISP",
]


def round_path(d: str, ndigits: int = 1) -> str:
    def repl(match: re.Match[str]) -> str:
        val = round(float(match.group(0)), ndigits)
        if val == int(val):
            return str(int(val))
        return f"{val:.{ndigits}f}".rstrip("0").rstrip(".")

    return re.sub(r"-?\d+\.\d+", repl, d)


def ensure_fonts(font_dir: Path) -> None:
    font_dir.mkdir(parents=True, exist_ok=True)
    for filename, url in FONT_URLS.items():
        dest = font_dir / filename
        if not dest.exists():
            print(f"Downloading {filename}...")
            urllib.request.urlretrieve(url, dest)


class FontInstance:
    def __init__(self, path: Path, axes: dict[str, float] | None = None):
        tt = TTFont(path)
        if axes and "fvar" in tt:
            tt = instantiateVariableFont(tt, axes, inplace=False)
        buf = io.BytesIO()
        tt.save(buf)
        self.font_bytes = buf.getvalue()
        self.upem = tt["head"].unitsPerEm
        self.glyph_set = tt.getGlyphSet()
        self.glyph_order = tt.getGlyphOrder()
        hb_blob = hb.Blob(self.font_bytes)
        hb_face = hb.Face(hb_blob)
        self.hb_font = hb.Font(hb_face)
        self.hb_font.scale = (self.upem, self.upem)

    def shape_to_path(
        self,
        text: str,
        font_size: float,
        x: float,
        baseline_y: float,
        letter_spacing: float = 0.0,
    ) -> tuple[str, float]:
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb_font, buf)
        scale = font_size / self.upem
        cursor_x = x
        parts: list[str] = []
        infos = buf.glyph_infos
        positions = buf.glyph_positions
        for i, (info, pos) in enumerate(zip(infos, positions)):
            gname = self.glyph_order[info.codepoint]
            gx = cursor_x + pos.x_offset * scale
            gy = baseline_y - pos.y_offset * scale
            svg_pen = SVGPathPen(self.glyph_set)
            t_pen = TransformPen(svg_pen, (scale, 0, 0, -scale, gx, gy))
            self.glyph_set[gname].draw(t_pen)
            d = svg_pen.getCommands()
            if d:
                parts.append(round_path(d, 1))
            cursor_x += pos.x_advance * scale
            if i < len(infos) - 1:
                cursor_x += letter_spacing
        return " ".join(parts), cursor_x - x

    def measure(self, text: str, font_size: float, letter_spacing: float = 0.0) -> float:
        _, width = self.shape_to_path(text, font_size, 0.0, 0.0, letter_spacing)
        return width


def build_header(
    theme_name: str,
    f_jakarta_600: FontInstance,
    f_jakarta_500: FontInstance,
    f_inter_400: FontInstance,
) -> str:
    t = THEMES[theme_name]
    fb_w = f_jakarta_600.measure("FB", 28, letter_spacing=0.6)
    fb_x = 1 + (74 - fb_w) / 2
    fb_path, _ = f_jakarta_600.shape_to_path("FB", 28, fb_x, 63.2, letter_spacing=0.6)

    eyebrow_path, _ = f_jakarta_500.shape_to_path(
        EYEBROW, 11.2, 99, 29, letter_spacing=1.25
    )
    name_path, _ = f_jakarta_600.shape_to_path(
        NAME, 38.5, 98, 69, letter_spacing=-0.95
    )
    sub_path, _ = f_inter_400.shape_to_path(
        SUBTITLE, 15.2, 99, 96, letter_spacing=0.05
    )
    grad_id = f"ms-monogram-{theme_name}"
    aria = xml_escape(
        f"{NAME}: civil engineer, engineering software and applied AI"
    )
    title_xml = xml_escape(NAME)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="114" '
        f'viewBox="0 0 800 114" role="img" '
        f'aria-label="{aria}">'
        f"<title>{title_xml}</title>"
        f'<defs><linearGradient id="{grad_id}" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0%" stop-color="{t["grad_start"]}"/>'
        f'<stop offset="100%" stop-color="{t["grad_end"]}"/>'
        f"</linearGradient></defs>"
        f'<rect x="1" y="16" width="74" height="74" rx="18" '
        f'fill="url(#{grad_id})" stroke="{t["mono_stroke"]}" stroke-width="1.25"/>'
        f'<path fill="{t["mono_ink"]}" d="{fb_path}"/>'
        f'<path fill="{t["accent"]}" d="{eyebrow_path}"/>'
        f'<path fill="{t["title"]}" d="{name_path}"/>'
        f'<path fill="{t["subtitle"]}" d="{sub_path}"/>'
        f'<line x1="0" y1="112" x2="800" y2="112" stroke="{t["rule"]}" stroke-width="1"/>'
        f'<line x1="0" y1="112" x2="75" y2="112" stroke="{t["accent_soft"]}" stroke-width="1.5"/>'
        f"</svg>"
    )


def build_button(
    label: str,
    icon_svg: str,
    theme_name: str,
    f_jakarta_500: FontInstance,
) -> str:
    t = THEMES[theme_name]
    font_size = 13.4
    tracking = 0.05
    tw = f_jakarta_500.measure(label, font_size, letter_spacing=tracking)
    w = round(14 + 15 + 8 + tw + 15, 1)
    h = 36
    tpath, _ = f_jakarta_500.shape_to_path(
        label, font_size, 37, 22.8, letter_spacing=tracking
    )
    label_xml = xml_escape(label)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="{label_xml}">'
        f"<title>{label_xml}</title>"
        f'<rect x="0.5" y="0.5" width="{round(w - 1, 1)}" height="{h - 1}" rx="10" '
        f'fill="{t["btn_bg"]}" stroke="{t["btn_stroke"]}" stroke-width="1"/>'
        f'<g transform="translate(13.5 10.6) scale(0.62)" fill="none" '
        f'stroke="{t["accent"]}" color="{t["accent"]}" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round">{icon_svg}</g>'
        f'<path fill="{t["btn_text"]}" d="{tpath}"/>'
        f"</svg>"
    )


def build_section_header(
    title: str,
    tag: str,
    theme_name: str,
    f_jakarta_600: FontInstance,
    f_jakarta_500: FontInstance,
) -> str:
    t = THEMES[theme_name]
    title_path, title_w = f_jakarta_600.shape_to_path(
        title, 18.5, 13, 21.5, letter_spacing=-0.15
    )
    tag_path = ""
    line_end = 800.0
    if tag:
        tag_w = f_jakarta_500.measure(tag, 10.5, letter_spacing=1.1)
        tag_x = 800.0 - tag_w
        tag_path_d, _ = f_jakarta_500.shape_to_path(
            tag, 10.5, tag_x, 19.2, letter_spacing=1.1
        )
        tag_path = f'<path fill="{t["subtitle"]}" opacity="0.85" d="{tag_path_d}"/>'
        line_end = tag_x - 14.0
    line_start = round(13 + title_w + 16, 1)
    title_xml = xml_escape(title)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="32" '
        f'viewBox="0 0 800 32" role="img" aria-label="{title_xml}">'
        f"<title>{title_xml}</title>"
        f'<rect x="0" y="7" width="3.5" height="17" rx="1.75" fill="{t["accent"]}"/>'
        f'<path fill="{t["title"]}" d="{title_path}"/>'
        f'<line x1="{line_start}" y1="15.5" x2="{round(line_end, 1)}" y2="15.5" '
        f'stroke="{t["rule"]}" stroke-width="1"/>'
        f"{tag_path}"
        f"</svg>"
    )


def build_stack_strip(theme_name: str, f_jakarta_500: FontInstance) -> str:
    t = THEMES[theme_name]
    font_size = 13.0
    tracking = 0.05
    h = 34
    gap = 9.5
    x = 0.5
    elems: list[str] = []
    for item in STACK_ITEMS:
        tw = f_jakarta_500.measure(item, font_size, letter_spacing=tracking)
        w = round(13 + 6 + 7.5 + tw + 14.5, 1)
        dot_c = t["dots"][item]
        tpath, _ = f_jakarta_500.shape_to_path(
            item, font_size, x + 26.5, 21.6, letter_spacing=tracking
        )
        elems.append(
            f'<rect x="{x:.1f}" y="0.5" width="{w:.1f}" height="{h - 1}" rx="8.5" '
            f'fill="{t["pill_bg"]}" stroke="{t["pill_stroke"]}" stroke-width="1"/>'
            f'<circle cx="{x + 15.5:.1f}" cy="17" r="3.2" fill="{dot_c}"/>'
            f'<path fill="{t["pill_text"]}" d="{tpath}"/>'
        )
        x += w + gap

    total_w = round(x - gap + 0.5, 1)
    aria = xml_escape("Languages and tools: " + ", ".join(STACK_ITEMS))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{h}" '
        f'viewBox="0 0 {total_w} {h}" role="img" aria-label="{aria}">'
        f"<title>{aria}</title>"
        f'{"".join(elems)}'
        f"</svg>"
    )


def main() -> None:
    font_dir = Path(os.environ.get("PROFILE_FONT_DIR", FONT_CACHE_DIR))
    ensure_fonts(font_dir)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    f_jakarta_600 = FontInstance(font_dir / "PlusJakartaSans.ttf", {"wght": 600})
    f_jakarta_500 = FontInstance(font_dir / "PlusJakartaSans.ttf", {"wght": 500})
    f_inter_400 = FontInstance(font_dir / "Inter.ttf", {"opsz": 16, "wght": 400})

    def write_verified(path: Path, svg: str) -> None:
        ET.fromstring(svg)  # Fail fast if any SVG is not well-formed XML
        path.write_text(svg, encoding="utf-8")

    for theme in ("dark", "light"):
        write_verified(
            ASSETS_DIR / f"header-{theme}.svg",
            build_header(theme, f_jakarta_600, f_jakarta_500, f_inter_400),
        )
        for slug, label, icon_svg in BUTTONS:
            write_verified(
                ASSETS_DIR / f"btn-{slug}-{theme}.svg",
                build_button(label, icon_svg, theme, f_jakarta_500),
            )
        write_verified(
            ASSETS_DIR / f"section-work-{theme}.svg",
            build_section_header(
                "Selected work",
                "RESEARCH & ENGINEERING",
                theme,
                f_jakarta_600,
                f_jakarta_500,
            ),
        )
        write_verified(
            ASSETS_DIR / f"section-stack-{theme}.svg",
            build_section_header(
                "Languages & tools",
                "PRIMARY STACK",
                theme,
                f_jakarta_600,
                f_jakarta_500,
            ),
        )
        write_verified(
            ASSETS_DIR / f"stack-{theme}.svg",
            build_stack_strip(theme, f_jakarta_500),
        )

    print(f"Generated and XML-verified {len(list(ASSETS_DIR.glob('*.svg')))} SVG files in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
