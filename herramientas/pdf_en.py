# RLR · AURELIA-300 — versión en inglés del documento original · Ricardo López Reyero
"""Builds sitio/AURELIA-300-en.pdf, the English translation of sitio/AURELIA-300.pdf.

The translated text lives in herramientas/i18n/AURELIA-300-en.md (light markdown:
"# " title, "## " sections, "1. " / "- " lists, **bold**, pipe tables with an
optional "{widths: …}" line above, ``` blocks for the prompts, which stay verbatim).

Usage (from the repo root):
    python3 herramientas/pdf_en.py

Needs reportlab 4 (on macOS's Python 3.9: pip3 install --user "reportlab>=4,<4.3")
and fontTools. Jost is a variable font: static weights are cut from
herramientas/fuentes/Jost*.ttf at build time. Glyphs Jost lacks (e.g. →) fall back
to DejaVu Sans, and the prompt blocks use DejaVu Sans Mono (both ship with
matplotlib); if DejaVu is not found the build still works with plain substitutes.
"""

import html
import os
import re
import sys
import tempfile
from pathlib import Path

from fontTools.ttLib import TTFont as FTFont
from fontTools.varLib import instancer
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (Flowable, KeepTogether, ListFlowable, ListItem,
                                Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "herramientas" / "fuentes"
SOURCE = ROOT / "herramientas" / "i18n" / "AURELIA-300-en.md"
OUTPUT = ROOT / "sitio" / "AURELIA-300-en.pdf"

TITLE = "AURELIA-300 — The Earth–Mars Interplanetary Aircraft"
AUTHOR = "Ricardo López Reyero"
SUBJECT = ("English translation of the original Spanish document (6 December 2026): "
           "concept, mission profile, propulsion, shape, materials, colors, interior, "
           "systems and passenger experience of a conceptual Earth–Mars spacecraft.")
KEYWORDS = "AURELIA-300, Aurelia, spacecraft, Mars, flying wing, 1 g, interplanetary, concept design"

# Palette (close to the original print).
INK = colors.HexColor("#1F1F1F")
TEXT = colors.HexColor("#2A2A2A")
MUTED = colors.HexColor("#6E6C68")
FAINT = colors.HexColor("#9A9893")
RULE = colors.HexColor("#DEDCD6")
HEAD_BG = colors.HexColor("#F4F3EF")
CODE_BG = colors.HexColor("#F5F5F2")
CHIP_BG = colors.HexColor("#EFEEEA")

PAGE_W, PAGE_H = A4
MARGIN_X = 50
FRAME_W = PAGE_W - 2 * MARGIN_X
BULLET_FONT = "Jost"  # Jost's own bullet is tiny; DejaVu's is used when available.


# ── Fonts ────────────────────────────────────────────────────────────────────

def _find(names):
    """First existing path for a DejaVu font: matplotlib's copy, then common places."""
    dirs = []
    try:
        import matplotlib  # noqa: WPS433
        dirs.append(Path(matplotlib.__file__).parent / "mpl-data" / "fonts" / "ttf")
    except Exception:
        pass
    dirs += [Path("/opt/homebrew/share/fonts"), Path("/usr/share/fonts/truetype/dejavu"),
             Path("/usr/share/fonts/TTF"), Path.home() / "Library" / "Fonts", Path("/Library/Fonts")]
    for d in dirs:
        for n in names:
            p = d / n
            if p.exists():
                return p
    return None


def register_fonts(tmp):
    """Cut static Jost instances and register them; returns cmaps for fallback checks."""
    cuts = {
        "Jost": ("Jost.ttf", 400),
        "Jost-Medium": ("Jost.ttf", 500),
        "Jost-SemiBold": ("Jost.ttf", 600),
        "Jost-Italic": ("Jost-Italic.ttf", 400),
        "Jost-SemiBoldItalic": ("Jost-Italic.ttf", 600),
    }
    cmaps = {}
    for name, (src, wght) in cuts.items():
        font = FTFont(str(FONTS / src))
        if "fvar" in font:
            font = instancer.instantiateVariableFont(font, {"wght": wght})
        # Each cut needs its own PostScript name, or the PDF merges them into one face.
        for rec in font["name"].names:
            if rec.nameID == 6:
                rec.string = name
        out = Path(tmp) / f"{name}.ttf"
        font.save(str(out))
        cmaps[name] = set(FTFont(str(out)).getBestCmap())
        pdfmetrics.registerFont(TTFont(name, str(out)))
    pdfmetrics.registerFontFamily("Jost", normal="Jost", bold="Jost-SemiBold",
                                  italic="Jost-Italic", boldItalic="Jost-SemiBoldItalic")

    sans = _find(["DejaVuSans.ttf"])
    mono = _find(["DejaVuSansMono.ttf"])
    fallback = mono_name = None
    if sans:
        pdfmetrics.registerFont(TTFont("DejaVuSans", str(sans)))
        fallback = "DejaVuSans"
    if mono:
        pdfmetrics.registerFont(TTFont("DejaVuSansMono", str(mono)))
        mono_name = "DejaVuSansMono"
    return cmaps["Jost"], fallback, mono_name or "Courier"


# ── Inline text ──────────────────────────────────────────────────────────────

class Inline:
    def __init__(self, jost_cmap, fallback):
        self.cmap = jost_cmap
        self.fallback = fallback

    def _glyphs(self, s):
        """Wrap characters Jost cannot draw in the fallback font (or a plain substitute)."""
        out = []
        for ch in s:
            if ord(ch) < 128 or ord(ch) in self.cmap:
                out.append(ch)
            elif self.fallback:
                out.append(f'<font name="{self.fallback}">{ch}</font>')
            else:
                out.append({"→": "-&gt;"}.get(ch, "?"))
        return "".join(out)

    def __call__(self, s):
        s = html.escape(s, quote=False)
        s = re.sub(r"(?<=\w)'(?=\w)", "’", s)          # apostrophes
        s = re.sub(r"(?<=s)'(?=\s|$|[.,;:)])", "’", s)  # plural possessive (Kids')
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
        # Wrap missing glyphs, leaving markup untouched.
        parts = re.split(r"(<[^>]+>)", s)
        return "".join(p if p.startswith("<") else self._glyphs(p) for p in parts)


# ── Custom flowables ─────────────────────────────────────────────────────────

class Chips(Flowable):
    """The small grey date/author pills under the title."""

    def __init__(self, items, font="Jost", size=8.8):
        super().__init__()
        self.items, self.font, self.size = items, font, size
        self.h = size + 8

    def wrap(self, aw, ah):
        return aw, self.h

    def draw(self):
        c = self.canv
        x = 0
        for i, txt in enumerate(self.items):
            w = pdfmetrics.stringWidth(txt, self.font, self.size) + 12
            c.setFillColor(CHIP_BG)
            c.roundRect(x, 0, w, self.h, 3, stroke=0, fill=1)
            c.setFillColor(MUTED)
            c.setFont(self.font, self.size)
            c.drawString(x + 6, 4.4, txt)
            x += w
            if i < len(self.items) - 1:
                c.setFillColor(FAINT)
                c.drawCentredString(x + 8, 4.4, "·")
                x += 16


class NumberedCanvas(rl_canvas.Canvas):
    """Adds "Page X of N" at the bottom right, as in the original."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved = []

    def showPage(self):
        self._saved.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved)
        for state in self._saved:
            self.__dict__.update(state)
            self.setFont("Jost", 6.8)
            self.setFillColor(FAINT)
            self.drawRightString(PAGE_W - MARGIN_X + 14, 26, f"Page {self._pageNumber} of {total}")
            super().showPage()
        super().save()


# ── Styles ───────────────────────────────────────────────────────────────────

def styles(mono):
    body = ParagraphStyle("body", fontName="Jost", fontSize=10.6, leading=16,
                          textColor=TEXT, spaceAfter=7.5, alignment=TA_LEFT)
    return {
        "title": ParagraphStyle("title", fontName="Jost-Medium", fontSize=27, leading=32,
                                textColor=INK, spaceAfter=9),
        "note": ParagraphStyle("note", parent=body, fontName="Jost-Italic", fontSize=9.6,
                               leading=13, textColor=MUTED, spaceBefore=7, spaceAfter=4),
        "h2": ParagraphStyle("h2", fontName="Jost-Medium", fontSize=18, leading=23,
                             textColor=INK, spaceBefore=19, spaceAfter=8, keepWithNext=1),
        "body": body,
        "lead": ParagraphStyle("lead", parent=body, keepWithNext=1),
        "item": ParagraphStyle("item", parent=body, spaceAfter=3),
        "cell": ParagraphStyle("cell", fontName="Jost", fontSize=9.5, leading=13.4, textColor=TEXT),
        "head": ParagraphStyle("head", fontName="Jost", fontSize=9.5, leading=13.4, textColor=MUTED),
        "code": ParagraphStyle("code", fontName=mono, fontSize=7.9, leading=11.9,
                               textColor=colors.HexColor("#333333")),
    }


# ── Markdown → flowables ─────────────────────────────────────────────────────

def make_table(rows, widths, st, inline):
    header, *body = rows
    data = [[Paragraph(inline(c), st["head"]) for c in header]]
    data += [[Paragraph(inline(c), st["cell"]) for c in r] for r in body]
    if not widths:
        widths = [1] * len(header)
    total = sum(widths)
    col_w = [FRAME_W * w / total for w in widths]
    t = Table(data, colWidths=col_w, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), "Jost", 9.5),
        ("GRID", (0, 0), (-1, -1), 0.6, RULE),
        ("BACKGROUND", (0, 0), (-1, 0), HEAD_BG),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6.5),
        ("TOPPADDING", (0, 0), (-1, -1), 5.2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6.4),
    ]))
    return [Spacer(1, 4), t, Spacer(1, 9)]


def make_code(lines, st):
    rows, pads, gap = [], [], True
    for line in lines:
        if not line.strip():
            gap = True
            continue
        rows.append([Paragraph(html.escape(line, quote=False), st["code"])])
        pads.append(9 if gap else 1.5)
        gap = False
    pads[0] = 13
    t = Table(rows, colWidths=[FRAME_W], hAlign="LEFT")
    cmds = [("FONT", (0, 0), (-1, -1), st["code"].fontName, 7.9),
            ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
            ("LEFTPADDING", (0, 0), (-1, -1), 13),
            ("RIGHTPADDING", (0, 0), (-1, -1), 13),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, -1), (-1, -1), 13)]
    cmds += [("TOPPADDING", (0, i), (-1, i), p) for i, p in enumerate(pads)]
    t.setStyle(TableStyle(cmds))
    return [Spacer(1, 3), t, Spacer(1, 10)]


def make_list(items, ordered, st, inline):
    """One ListFlowable per item, so a lead-in line can stay glued to the first item."""
    out = []
    for n, t in enumerate(items, 1):
        kw = dict(leftIndent=19, bulletFontName="Jost" if ordered else BULLET_FONT,
                  bulletFontSize=10.6 if ordered else 9.5, bulletColor=TEXT,
                  spaceBefore=0, spaceAfter=7 if n == len(items) else 0)
        item = [ListItem(Paragraph(inline(t), st["item"]))]
        if ordered:
            out.append(ListFlowable(item, bulletType="1", start=n, bulletFormat="%s.", **kw))
        else:
            out.append(ListFlowable(item, bulletType="bullet", start="•", **kw))
    return out


def glue_lead(story, flows, keep_all=False):
    """Keep a "Something:" lead-in on the same page as what follows it."""
    lead = []
    if story and isinstance(story[-1], Paragraph) and story[-1].style.name == "lead":
        lead = [story.pop()]
    if keep_all:
        return [KeepTogether(lead + flows)]
    return [KeepTogether(lead + flows[:1])] + flows[1:] if lead else flows


def parse(md, st, inline):
    story = []
    lines = md.splitlines()
    i, widths = 0, None
    num_re, bul_re = re.compile(r"^\d+\.\s+(.*)"), re.compile(r"^-\s+(.*)")
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip() or (line.startswith("<!--") and line.endswith("-->")):
            i += 1
            continue
        if line.startswith("```"):
            block = []
            i += 1
            while not lines[i].startswith("```"):
                block.append(lines[i])
                i += 1
            story += make_code(block, st)
            i += 1
            continue
        if line.startswith("# "):
            story.append(Paragraph(inline(line[2:]), st["title"]))
        elif line.startswith("## "):
            story.append(Paragraph(inline(line[3:]), st["h2"]))
        elif line.startswith("{meta:"):
            story.append(Chips([s.strip() for s in line[6:-1].split("|")]))
        elif line.startswith("{note:"):
            story.append(Paragraph(inline(line[6:-1].strip()), st["note"]))
            story.append(Spacer(1, 4))
        elif line.startswith("{widths:"):
            widths = [float(x) for x in line[8:-1].split()]
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            # Short tables move whole to the next page, as in the original; long ones split.
            story += glue_lead(story, make_table(rows, widths, st, inline), keep_all=len(rows) <= 7)
            widths = None
            continue
        elif num_re.match(line) or bul_re.match(line):
            rx = num_re if num_re.match(line) else bul_re
            items = []
            while i < len(lines) and rx.match(lines[i]):
                items.append(rx.match(lines[i]).group(1))
                i += 1
            story += glue_lead(story, make_list(items, rx is num_re, st, inline))
            continue
        else:
            para = [line]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"^(#|\||-\s|\d+\.\s|```|\{)", lines[i + 1]):
                i += 1
                para.append(lines[i].strip())
            text = " ".join(para)
            st_name = "lead" if text.rstrip("*").endswith(":") else "body"
            story.append(Paragraph(inline(text), st[st_name]))
        i += 1
    return story


def build():
    with tempfile.TemporaryDirectory() as tmp:
        global BULLET_FONT
        jost_cmap, fallback, mono = register_fonts(tmp)
        BULLET_FONT = fallback or "Jost"
        st = styles(mono)
        inline = Inline(jost_cmap, fallback)
        story = parse(SOURCE.read_text(encoding="utf-8"), st, inline)
        doc = SimpleDocTemplate(
            str(OUTPUT), pagesize=A4,
            leftMargin=MARGIN_X, rightMargin=MARGIN_X, topMargin=46, bottomMargin=54,
            title=TITLE, author=AUTHOR, subject=SUBJECT, keywords=KEYWORDS,
            creator="herramientas/pdf_en.py · Ricardo López Reyero", lang="en",
            initialFontName="Jost",
        )
        doc.build(story, canvasmaker=NumberedCanvas)
    size = os.path.getsize(OUTPUT)
    print(f"{OUTPUT.relative_to(ROOT)} · {size / 1024:.0f} KB")


if __name__ == "__main__":
    sys.exit(build())
