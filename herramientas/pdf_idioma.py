# RLR · AURELIA-300 — el documento original en los idiomas nuevos · Ricardo López Reyero
"""Builds sitio/AURELIA-300-<lang>.pdf (pt, fr, de, ja, zh) from the English source
herramientas/i18n/AURELIA-300-en.md and the three-layer translations in
herramientas/i18n/<lang>-documento.json (made by: traducir.py --documento).

Same layout as pdf_en.py. Japanese and Chinese use Hiragino (macOS) for their
characters: the system font is CFF, which reportlab cannot embed, so the glyphs the
document needs are cut out and converted to TrueType at build time.

    python3 herramientas/pdf_idioma.py            (all languages with a complete translation)
    python3 herramientas/pdf_idioma.py --lang ja
A language with a single missing piece is not built (never a half-translated PDF).
"""

import json
import os
import re
import sys
import tempfile
from pathlib import Path

from fontTools import subset as ftsubset
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont as FTFont, newTable
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pdf_en as B          # noqa: E402  (layout, styles, parser)
import segmentos as S       # noqa: E402
import idiomas as I         # noqa: E402

_RLR = "Ricardo López Reyero"
CHIPS = B.Chips
I18N = B.ROOT / "herramientas" / "i18n"
CJK = {"ja": ("/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc", 0, "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc", 0),
       "zh": ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0, "/System/Library/Fonts/Hiragino Sans GB.ttc", 2)}
SUBJECT_EN = ("English translation of the original Spanish document (6 December 2026): concept, mission profile, propulsion, "
              "shape, materials, colors, interior, systems and passenger experience of a conceptual Earth–Mars spacecraft.")
KEYWORDS_EN = "spacecraft, Mars, flying wing, interplanetary, concept design"
PAGE_EN = "Page {n} of {total}"


# ── translations ─────────────────────────────────────────────────────────────

def diccionario(lang):
    ruta = I18N / f"{lang}-documento.json"
    if not ruta.exists():
        return None
    piezas = json.loads(ruta.read_text(encoding="utf-8")).get("piezas", {})
    return {k: v.get("c3") for k, v in piezas.items() if v.get("c3")}


class Falta(Exception):
    pass


def tr_fn(dic):
    def tr(t):
        if not re.search(r"[A-Za-z]", t) or t == "Ricardo López Reyero":
            return t
        v = dic.get(S.clave("doc:" + t))
        if v is None:
            raise Falta(t)
        return v
    return tr


def traducir_md(md, tr):
    """Same structure as the English source, every text replaced (prompt blocks stay verbatim)."""
    out, lines, i = [], md.splitlines(), 0
    while i < len(lines):
        l = lines[i].rstrip()
        if not l.strip() or (l.startswith("<!--") and l.endswith("-->")) or l.startswith("{widths:"):
            out.append(l)
        elif l.startswith("```"):
            out.append(l)
            i += 1
            while not lines[i].startswith("```"):
                out.append(lines[i])
                i += 1
            out.append(lines[i])
        elif l.startswith("# ") or l.startswith("## "):
            a, b = l.split(" ", 1)
            out.append(f"{a} {tr(b)}")
        elif l.startswith("{meta:"):
            out.append("{meta: " + " | ".join(tr(x.strip()) for x in l[6:-1].split("|")) + "}")
        elif l.startswith("{note:"):
            out.append("{note: " + tr(l[6:-1].strip()) + "}")
        elif l.startswith("|"):
            cells = [c.strip() for c in l.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                out.append(l)
            else:
                out.append("| " + " | ".join(tr(c).replace("|", "/") if c else c for c in cells) + " |")
        elif re.match(r"^(\d+\.|-)\s+", l):
            m = re.match(r"^((\d+\.|-)\s+)(.*)", l)
            out.append(m.group(1) + tr(m.group(3)))
        else:
            para = [l]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"^(#|\||-\s|\d+\.\s|```|\{)", lines[i + 1]):
                i += 1
                para.append(lines[i].strip())
            out.append(tr(" ".join(para)))
        i += 1
    return "\n".join(out) + "\n"


# ── Japanese / Chinese font: cut + CFF → TrueType ────────────────────────────

def cjk_ttf(ruta, indice, texto, nombre, destino):
    f = FTFont(ruta, fontNumber=indice)
    opts = ftsubset.Options()
    opts.layout_features = []
    opts.name_IDs = ["*"]
    opts.notdef_outline = True
    sub = ftsubset.Subsetter(opts)
    sub.populate(text=texto + "0123456789")
    sub.subset(f)
    gs = f.getGlyphSet()
    orden = f.getGlyphOrder()
    glyf = newTable("glyf")
    glyf.glyphOrder = orden
    glyf.glyphs = {}
    for g in orden:
        pen = TTGlyphPen(gs)
        gs[g].draw(Cu2QuPen(pen, 1.0, reverse_direction=True))
        glyf.glyphs[g] = pen.glyph()
    f["loca"] = newTable("loca")
    f["glyf"] = glyf
    for t in ("CFF ", "VORG"):
        if t in f:
            del f[t]
    glyf.compile(f)
    hmtx = f["hmtx"]
    for g, gl in glyf.glyphs.items():
        if hasattr(gl, "xMin"):
            hmtx[g] = (hmtx[g][0], gl.xMin)
    maxp = newTable("maxp")
    maxp.tableVersion = 0x00010000
    for a in ("maxZones", "maxTwilightPoints", "maxStorage", "maxFunctionDefs", "maxInstructionDefs",
              "maxStackElements", "maxSizeOfInstructions", "maxComponentElements"):
        setattr(maxp, a, 1 if a == "maxZones" else 0)
    f["maxp"] = maxp
    post = f["post"]
    post.formatType = 2.0
    post.extraNames, post.mapping, post.glyphOrder = [], {}, orden
    f["head"].glyphDataFormat = 0
    for rec in f["name"].names:
        if rec.nameID in (4, 6):
            rec.string = nombre
    f.sfntVersion = "\x00\x01\x00\x00"
    f.save(destino)
    pdfmetrics.registerFont(TTFont(nombre, destino))
    return set(FTFont(destino).getBestCmap())


class InlineMulti(B.Inline):
    """Jost first; then the CJK face; then DejaVu. Runs of the same face share one <font> tag."""

    def __init__(self, jost_cmap, fallback, cjk_cmap=None):
        super().__init__(jost_cmap, fallback)
        self.cjk = cjk_cmap or set()

    def _cara(self, ch):
        o = ord(ch)
        if o < 128 or o in self.cmap:
            return None
        if o in self.cjk:
            return "CJK"
        return self.fallback or "?"

    def _glyphs(self, s):
        out, run, cara = [], [], None

        def flush():
            if not run:
                return
            t = "".join(run)
            if cara is None:
                out.append(t)
            elif cara == "?":
                out.append("".join({"→": "-&gt;"}.get(c, "?") for c in t))
            else:
                out.append(f'<font name="{cara}">{t}</font>')

        for ch in s:
            c = self._cara(ch)
            if c != cara:
                flush()
                run, cara = [], c
            run.append(ch)
        flush()
        return "".join(out)


# ── build ────────────────────────────────────────────────────────────────────

def construir(lang):
    dic = diccionario(lang)
    if not dic:
        print(f"  pdf {lang}: sin traducción todavía (corre traducir.py --documento)")
        return False
    tr = tr_fn(dic)
    md_en = B.SOURCE.read_text(encoding="utf-8")
    try:
        md = traducir_md(md_en, tr)
        page = tr(PAGE_EN)
        subject = tr(SUBJECT_EN)
        keywords = "AURELIA-300, Aurelia, " + tr(KEYWORDS_EN)
    except Falta as e:
        print(f"  pdf {lang}: falta traducir «{str(e)[:70]}»; se queda el anterior")
        return False
    if "{n}" not in page or "{total}" not in page:
        page = "{n} / {total}"
    titulo = next(l[2:] for l in md.splitlines() if l.startswith("# "))
    salida = B.ROOT / "sitio" / f"AURELIA-300-{lang}.pdf"
    es_cjk = lang in CJK
    with tempfile.TemporaryDirectory() as tmp:
        jost_cmap, fallback, mono = B.register_fonts(tmp)
        B.BULLET_FONT = fallback or "Jost"
        cjk_cmap = None
        pie_font = "Jost"
        if es_cjk:
            r, i, rb, ib = CJK[lang]
            texto = "".join(sorted(set(md + page)))
            cjk_cmap = cjk_ttf(r, i, texto, "CJK", os.path.join(tmp, "cjk.ttf"))
            cjk_ttf(rb, ib, texto, "CJK-Bold", os.path.join(tmp, "cjk-bold.ttf"))
            pdfmetrics.registerFontFamily("CJK", normal="CJK", bold="CJK-Bold", italic="CJK", boldItalic="CJK-Bold")
            pie_font = "CJK"
        st = B.styles(mono)
        if es_cjk:
            for s in st.values():
                if s.name != "code":
                    s.wordWrap = "CJK"
                    s.leading = round(s.leading * 1.12, 1)
        inline = InlineMulti(jost_cmap, fallback, cjk_cmap)

        class Chips(CHIPS):
            def __init__(self, items, font="Jost", size=8.8):
                super().__init__(items, font=pie_font if es_cjk else font, size=size)

        class Canvas(B.NumberedCanvas):
            def save(self):
                total = len(self._saved)
                for state in self._saved:
                    self.__dict__.update(state)
                    self.setFont(pie_font, 6.8)
                    self.setFillColor(B.FAINT)
                    self.drawRightString(B.PAGE_W - B.MARGIN_X + 14, 26, page.replace("{n}", str(self._pageNumber)).replace("{total}", str(total)))
                    B.rl_canvas.Canvas.showPage(self)
                B.rl_canvas.Canvas.save(self)

        B.Chips = Chips
        story = B.parse(md, st, inline)
        doc = SimpleDocTemplate(
            str(salida), pagesize=A4,
            leftMargin=B.MARGIN_X, rightMargin=B.MARGIN_X, topMargin=46, bottomMargin=54,
            title=re.sub(r"\*\*", "", titulo), author=B.AUTHOR, subject=subject, keywords=keywords,
            creator="herramientas/pdf_idioma.py · Ricardo López Reyero", lang=I.IDIOMAS[lang][1],
            initialFontName="Jost",
        )
        doc.build(story, canvasmaker=Canvas)
    print(f"  {salida.relative_to(B.ROOT)} · {os.path.getsize(salida) / 1024:.0f} KB")
    return True


def main():
    langs = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--lang=")]
    if "--lang" in sys.argv:
        langs = [sys.argv[sys.argv.index("--lang") + 1]]
    for lang in langs or I.NUEVOS:
        construir(lang)


if __name__ == "__main__":
    main()
