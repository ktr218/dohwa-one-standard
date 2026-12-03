# -*- coding: utf-8 -*-
"""장표(PPTX)를 만든다. python-pptx 가 있어야 한다(pip install python-pptx).

    python make_deck.py --list                                   유형 · 스타일 보기
    python make_deck.py --type kickoff --style form --out a.pptx  유형 뼈대(빈 템플릿)
    python make_deck.py --spec deck.json --style form --out a.pptx  내용을 채운 장표
    python make_deck.py --all <폴더>                              모든 유형 × 스타일 템플릿
    python make_deck.py --catalog a.pptx --style form             장표 패턴 모음

스타일
    form    양식형  A4 가로. 인쇄해서 나눠 주는 보고 · 심의 자료
    design  디자인형  16:9. 화면에 띄워 발표하는 자료

내용 파일(deck.json)의 모양은 references/spec.md 에 있다.
"""
import argparse
import datetime
import io
import json
import re
import sys
import zipfile
from pathlib import Path

try:
    from lxml import etree
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.dml import MSO_LINE
    from pptx.enum.shapes import MSO_SHAPE, PP_PLACEHOLDER
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    from pptx.oxml.ns import qn
    from pptx.util import Pt
except ImportError:  # 안내만 하고 끝낸다
    print("python-pptx 가 없습니다. 먼저 설치합니다 : pip install python-pptx")
    sys.exit(2)

HERE = Path(__file__).resolve().parent
TYPES_FILE = HERE.parent / "assets" / "deck_types.json"
FONT = "맑은 고딕"
FIXED = datetime.datetime(2026, 1, 1)
ROMAN = "ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ"

STYLES = {
    "form": {
        "size": (9906000, 6858000),
        "ink": "1F2933", "navy": "1F3864", "blue": "2E75B6", "pale": "DEEAF6", "line": "B4C2D3",
        "accent": "C00000", "gray": "6B7280", "slot": "F3F5F7",
        "f": {"ch": 11, "title": 22, "lead": 13, "head": 13, "body": 12, "sub": 11, "table": 10.5, "kv": 11,
              "note": 9, "take": 13, "num": 30, "unit": 14, "foot": 8.5},
        "mx": 0.04, "lead_y": 0.172, "body_y": 0.235, "body_b": 0.895, "take_y": 0.838, "take_h": 0.058,
        "src_y": 0.905, "max_chars": 600, "max_rows": 10, "max_cols": 8,
    },
    "design": {
        "size": (12192000, 6858000),
        "ink": "16242B", "navy": "0E4A53", "blue": "3F7C85", "pale": "E8EEEE", "line": "C9D3D4",
        "accent": "B08D57", "gray": "6B7778", "slot": "F2F4F4",
        "f": {"ch": 12, "title": 30, "lead": 18, "head": 16, "body": 18, "sub": 15, "table": 14, "kv": 16,
              "note": 11, "take": 18, "num": 54, "unit": 20, "foot": 9},
        "mx": 0.055, "lead_y": 0.225, "body_y": 0.305, "body_b": 0.88, "take_y": 0.815, "take_h": 0.062,
        "src_y": 0.888, "max_chars": 260, "max_rows": 6, "max_cols": 5,
    },
}
LIMITS = {"title": 28, "lead": 70, "take": 70, "numbers": 4, "flow": 6}


def rgb(h):
    return RGBColor.from_string(h)


def load_types():
    return json.loads(TYPES_FILE.read_text(encoding="utf-8"))


class Deck:
    def __init__(self, style, spec):
        self.style, self.s, self.spec = style, STYLES[style], spec
        self.f = self.s["f"]
        self.W, self.H = self.s["size"]
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = self.W, self.H
        self.warn = []
        self._theme()
        self._layouts()

    # ---- 바탕 -------------------------------------------------------------
    def _theme(self):
        part = self.prs.slide_master.part.part_related_by(RT.THEME)
        x = part.blob.decode("utf-8")
        s = self.s
        for tag, val in (("dk2", s["navy"]), ("lt2", s["pale"]), ("accent1", s["navy"]), ("accent2", s["blue"]),
                         ("accent3", s["accent"]), ("accent4", s["gray"]), ("accent5", s["line"]), ("accent6", s["ink"])):
            x = re.sub(r'(<a:%s>\s*<a:srgbClr val=")[0-9A-Fa-f]{6}' % tag, lambda m: m.group(1) + val, x)
        x = re.sub(r'(<a:(?:major|minor)Font>\s*<a:latin typeface=")[^"]*', lambda m: m.group(1) + FONT, x)
        x = re.sub(r'(<a:ea typeface=")[^"]*', lambda m: m.group(1) + FONT, x)
        part._blob = x.encode("utf-8")
        cp = self.prs.core_properties
        cp.author = cp.last_modified_by = "DOHWA ONE Standard"
        cp.title = self.spec.get("title", "")
        cp.created = cp.modified = cp.last_printed = FIXED
        cp.revision = 1
        cp.comments = ""

    def _layouts(self):
        m = self.prs.slide_master
        lays = list(m.slide_layouts)
        self.L_cover, self.L_body, self.L_plain = lays[0], lays[5], lays[6]
        keep = (self.L_cover, self.L_body, self.L_plain)
        for lay in lays:
            if lay not in keep:
                m.slide_layouts.remove(lay)
        for lay, name in zip(keep, ("표지", "본문", "빈 화면")):
            lay._element.cSld.set("name", name)
            for ph in list(lay.placeholders):
                if ph.placeholder_format.type in (PP_PLACEHOLDER.DATE, PP_PLACEHOLDER.FOOTER, PP_PLACEHOLDER.SLIDE_NUMBER):
                    ph._element.getparent().remove(ph._element)
        s, f = self.s, self.f
        mx = s["mx"]
        # 본문 : 제목 자리 + 머리 줄 + 바닥(사업명 · 쪽 번호)
        title = self.L_body.placeholders[0]
        if self.style == "form":
            self._ph(title, (0.115, 0.078, 0.845, 0.068), f["title"], s["navy"], True)
            rule_y = 0.155
        else:
            self._ph(title, (mx, 0.095, 1 - 2 * mx, 0.095), f["title"], s["ink"], True)
            rule_y = 0.2

        def body_deco(sl):
            self.line(sl, mx, rule_y, 1 - mx, rule_y, s["navy"], 1.5 if self.style == "form" else 0.75)
            self.line(sl, mx, 0.94, 1 - mx, 0.94, s["line"], 0.5)
            self.text(sl, (mx, 0.946, 0.7, 0.03), self.spec.get("title", ""), f["foot"], s["gray"], anchor="m")
            self._pageno(sl, (1 - mx - 0.1, 0.946, 0.1, 0.03))

        self._decorate(self.L_body, body_deco)
        # 표지 : 제목 · 부제 자리
        ct, st = self.L_cover.placeholders[0], self.L_cover.placeholders[1]
        if self.style == "form":
            self._ph(ct, (0.08, 0.3, 0.84, 0.12), 26, s["navy"], True, "ctr")
            self._ph(st, (0.08, 0.44, 0.84, 0.14), 40, s["ink"], True, "ctr")

            def cover_deco(sl):
                self.box(sl, (0, 0, 1, 0.035), fill=s["navy"])
                self.line(sl, 0.3, 0.6, 0.7, 0.6, s["blue"], 1.5)
                self.line(sl, mx, 0.86, 1 - mx, 0.86, s["line"], 0.5)
        else:
            self._ph(ct, (0.07, 0.3, 0.8, 0.26), 40, "FFFFFF", True)
            self._ph(st, (0.07, 0.2, 0.8, 0.07), 16, s["accent"], True)

            def cover_deco(sl):
                self.box(sl, (0, 0, 1, 1), fill=s["navy"])
                self.line(sl, 0.07, 0.6, 0.19, 0.6, s["accent"], 2.25)

        self._decorate(self.L_cover, cover_deco, front=False)

    def _ph(self, ph, rect, size, color, bold, align="l"):
        ph.left, ph.top, ph.width, ph.height = self.r(*rect)
        body = ph._element.txBody
        bp = body.find(qn("a:bodyPr"))
        for k, v in (("lIns", "0"), ("rIns", "0"), ("tIns", "0"), ("bIns", "0"), ("anchor", "ctr")):
            bp.set(k, v)
        for c in list(bp):
            bp.remove(c)
        etree.SubElement(bp, qn("a:normAutofit"))
        lst = body.find(qn("a:lstStyle"))
        if lst is None:
            lst = etree.Element(qn("a:lstStyle"))
            bp.addnext(lst)
        for c in list(lst):
            lst.remove(c)
        lvl = etree.SubElement(lst, qn("a:lvl1pPr"), algn=align, marL="0", indent="0")
        etree.SubElement(lvl, qn("a:buNone"))
        d = etree.SubElement(lvl, qn("a:defRPr"), sz=str(int(size * 100)), b="1" if bold else "0")
        etree.SubElement(etree.SubElement(d, qn("a:solidFill")), qn("a:srgbClr"), val=color)
        etree.SubElement(d, qn("a:latin"), typeface=FONT)
        etree.SubElement(d, qn("a:ea"), typeface=FONT)

    def _decorate(self, layout, draw, front=True):
        """임시 장에 그린 도형을 배치(레이아웃)로 옮긴다."""
        sl = self.prs.slides.add_slide(layout)
        for ph in list(sl.placeholders):
            ph._element.getparent().remove(ph._element)
        draw(sl)
        tree = layout.shapes._spTree
        at = 2  # nvGrpSpPr · grpSpPr 다음 = 맨 뒤(자리 표시 아래)
        for el in list(sl.shapes._spTree):
            if el.tag in (qn("p:sp"), qn("p:cxnSp")):
                if front:
                    tree.append(el)
                else:
                    tree.insert(at, el)
                    at += 1
        for i, c in enumerate(tree.iter(qn("p:cNvPr")), 1):
            c.set("id", str(i))
        ids = self.prs.slides._sldIdLst
        sid = ids[-1]
        self.prs.part.drop_rel(sid.rId)
        ids.remove(sid)

    def _pageno(self, sl, rect):
        tb = self.text(sl, rect, "‹#›", self.f["foot"] + 1.5, self.s["navy"], bold=True, align="r", anchor="m")
        p = tb.text_frame.paragraphs[0]._p
        r = p.find(qn("a:r"))
        fld = etree.Element(qn("a:fld"), type="slidenum", id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}")
        for c in list(r):
            fld.append(c)
        p.replace(r, fld)

    # ---- 기본 도형 ----------------------------------------------------------
    def r(self, x, y, w, h):
        return int(x * self.W), int(y * self.H), int(w * self.W), int(h * self.H)

    def _plain(self, sh):
        st = sh._element.find(qn("p:style"))
        if st is not None:
            sh._element.remove(st)

    def box(self, sl, rect, fill=None, line=None, lw=0.75, dash=False, round_=False):
        sh = sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if round_ else MSO_SHAPE.RECTANGLE, *self.r(*rect))
        self._plain(sh)
        if round_:
            sh.adjustments[0] = 0.12
        if fill:
            sh.fill.solid()
            sh.fill.fore_color.rgb = rgb(fill)
        else:
            sh.fill.background()
        if line:
            sh.line.color.rgb = rgb(line)
            sh.line.width = Pt(lw)
            if dash:
                sh.line.dash_style = MSO_LINE.DASH
        else:
            sh.line.fill.background()
        return sh

    def line(self, sl, x1, y1, x2, y2, color, lw=0.75):
        c = sl.shapes.add_connector(1, int(x1 * self.W), int(y1 * self.H), int(x2 * self.W), int(y2 * self.H))
        self._plain(c)
        c.line.color.rgb = rgb(color)
        c.line.width = Pt(lw)
        return c

    def run(self, p, s, size, color, bold=False):
        """{{ }} 로 감싼 곳은 강조색 · 굵게."""
        for i, part in enumerate(re.split(r"\{\{(.+?)\}\}", str(s))):
            if not part:
                continue
            r = p.add_run()
            r.text = part
            hi = i % 2 == 1
            r.font.size = Pt(size)
            r.font.bold = bold or hi
            r.font.color.rgb = rgb(self.s["accent"] if hi else color)
            r.font.name = FONT
            rp = r._r.get_or_add_rPr()
            ea = rp.find(qn("a:ea"))
            if ea is None:
                ea = etree.SubElement(rp, qn("a:ea"))
            ea.set("typeface", FONT)

    def put(self, sh, lines, size, color, bold=False, align="l", anchor="t", inset=0.0, gap=0):
        tf = sh.text_frame
        tf.word_wrap = True
        m = int(inset * self.W)
        tf.margin_left = tf.margin_right = m
        tf.margin_top = tf.margin_bottom = int(m * 0.5)
        tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
        lines = lines if isinstance(lines, (list, tuple)) else [lines]
        for i, ln in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
            if gap:
                p.space_after = Pt(gap)
            if isinstance(ln, dict):
                self.run(p, ln["t"], ln.get("size", size), ln.get("color", color), ln.get("bold", bold))
            else:
                self.run(p, ln, size, color, bold)
        return sh

    def text(self, sl, rect, lines, size, color, bold=False, align="l", anchor="t", gap=0):
        tb = sl.shapes.add_textbox(*self.r(*rect))
        return self.put(tb, lines, size, color, bold, align, anchor, gap=gap)

    # ---- 블록 ---------------------------------------------------------------
    def b_head(self, sl, x, y, w, h, b):
        s, f = self.s, self.f
        k = 0.012 * (self.H / self.W) if self.style == "design" else 0.011
        self.box(sl, (x, y + h * 0.3, k, h * 0.4 * 1.0), fill=s["blue"] if self.style == "form" else s["accent"])
        self.text(sl, (x + k + 0.008, y, w - k - 0.008, h), b["text"], f["head"], s["navy"], bold=True, anchor="m")

    def b_bullets(self, sl, x, y, w, h, b):
        s, f = self.s, self.f
        marks = ["□ ", "○ ", "- ", "· "] if self.style == "form" else ["", "· ", "- ", "· "]
        tb = sl.shapes.add_textbox(*self.r(x, y, w, h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        first = True
        for it in b.get("items", []):
            t, lv = (it, 0) if isinstance(it, str) else (it[0], int(it[1]))
            lv = max(0, min(lv, 3))
            size = f["body"] if lv == 0 else f["sub"]
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            hang = int(12700 * size * (1.45 if marks[lv] else 0))
            pp = p._p.get_or_add_pPr()
            pp.set("marL", str(int(12700 * 14 * lv) + hang))
            pp.set("indent", str(-hang))
            p.space_after = Pt(5 if lv == 0 else 3)
            p.line_spacing = 1.12
            bold = lv == 0 and self.style == "design"
            self.run(p, marks[lv] + t, size, s["ink"] if lv == 0 else "3D4852", bold)

    def b_kv(self, sl, x, y, w, h, b):
        s, f = self.s, self.f
        rows = b.get("rows", [])
        if not rows:
            return
        lw = w * b.get("label_w", 0.26)
        rh = min(h / len(rows), 0.085 if self.style == "form" else 0.1)
        gap = rh * 0.14
        for i, (k, v) in enumerate(rows):
            yy = y + i * rh
            if self.style == "form":
                lab = self.box(sl, (x, yy, lw, rh - gap), fill=s["pale"])
                self.put(lab, k, f["kv"], s["navy"], True, "c", "m")
                self.line(sl, x + lw, yy + rh - gap, x + w, yy + rh - gap, s["line"], 0.5)
            else:
                self.text(sl, (x, yy, lw, rh - gap), k, f["kv"] - 1, s["blue"], True, anchor="m")
                self.line(sl, x, yy + rh - gap, x + w, yy + rh - gap, s["line"], 0.5)
            self.text(sl, (x + lw + 0.012, yy, w - lw - 0.012, rh - gap), v, f["kv"], s["ink"], anchor="m")

    def _cell(self, c, t, size, color, bold=False, fill=None, align="c", sides="LRTB", lc=None, lw=6350):
        tf = c.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
        self.run(p, t, size, color, bold)
        if not p.runs:  # 빈 칸도 글씨 크기를 지킨다
            ep = p._p.get_or_add_endParaRPr()
            ep.set("sz", str(int(size * 100)))
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        c.margin_left = c.margin_right = int(0.006 * self.W)
        c.margin_top = c.margin_bottom = int(0.004 * self.H)
        c.fill.solid()
        c.fill.fore_color.rgb = rgb(fill or "FFFFFF")
        tcPr = c._tc.get_or_add_tcPr()
        for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
            old = tcPr.find(qn(tag))
            if old is not None:
                tcPr.remove(old)
        for i, side in enumerate("LRTB"):  # 선은 채움보다 앞에 와야 한다
            ln = etree.Element(qn("a:ln" + side), w=str(lw if side in sides else 0), cap="flat", cmpd="sng", algn="ctr")
            if side in sides:
                etree.SubElement(etree.SubElement(ln, qn("a:solidFill")), qn("a:srgbClr"), val=lc or self.s["line"])
                etree.SubElement(ln, qn("a:prstDash"), val="solid")
            else:
                etree.SubElement(ln, qn("a:noFill"))
            tcPr.insert(i, ln)

    def b_table(self, sl, x, y, w, h, b):
        s, f = self.s, self.f
        head, rows = b.get("head", []), b.get("rows", [])
        nc = max([len(head)] + [len(r) for r in rows] + [1])
        nr = len(rows) + (1 if head else 0)
        if not nr:
            return
        rh = min(h / nr, 0.075 if self.style == "form" else 0.095)
        gf = sl.shapes.add_table(nr, nc, *self.r(x, y, w, rh * nr))
        tbl = gf.table
        tbl.first_row = bool(head)
        tbl.horz_banding = False
        ws = b.get("widths") or [1] * nc
        ws = (list(ws) + [1] * nc)[:nc]
        tot = float(sum(ws))
        for i in range(nc):
            tbl.columns[i].width = int(w * self.W * ws[i] / tot)
        for i in range(nr):
            tbl.rows[i].height = int(rh * self.H)
        hi = b.get("hi_col")
        aligns = b.get("align") or []
        form = self.style == "form"
        size = b.get("size", f["table"])
        r0 = 0
        if head:
            for j in range(nc):
                t = head[j] if j < len(head) else ""
                if form:
                    self._cell(tbl.cell(0, j), t, size, "FFFFFF", True, fill=s["navy"], lc="FFFFFF")
                else:
                    self._cell(tbl.cell(0, j), t, size, s["navy"], True, sides="B", lc=s["navy"], lw=15875)
            r0 = 1
        for i, row in enumerate(rows):
            for j in range(nc):
                t = row[j] if j < len(row) else ""
                al = aligns[j] if j < len(aligns) else ("c" if form else "l")
                fill = s["pale"] if hi is not None and j == hi else None
                if form and j == 0 and b.get("first_col", True):
                    fill = fill or "F2F6FB"
                bold = (hi is not None and j == hi) or (j == 0 and b.get("first_col", True))
                self._cell(tbl.cell(r0 + i, j), t, size, s["ink"], bold, fill=fill, align=al,
                           sides="LRTB" if form else "B")
        return tbl

    def b_schedule(self, sl, x, y, w, h, b):
        s = self.s
        cols = b.get("cols") or [str(i) for i in range(1, 13)]
        rows = b.get("rows", [])
        head = [b.get("label", "구분")] + [str(c) for c in cols]
        tbl = self.b_table(sl, x, y, w, h, {"head": head, "rows": [[r[0]] + [""] * len(cols) for r in rows],
                                              "widths": [b.get("label_w", 4)] + [1] * len(cols), "align": ["l"]})
        for i, r in enumerate(rows):
            a, z = int(r[1]), int(r[2])
            for j in range(a, z + 1):
                if 1 <= j <= len(cols):
                    c = tbl.cell(i + 1, j)
                    c.fill.solid()
                    c.fill.fore_color.rgb = rgb(s["blue"] if not (len(r) > 3 and r[3]) else s["accent"])

    def b_figure(self, sl, x, y, w, h, b):
        s, f = self.s, self.f
        cap = b.get("caption", "")
        ch = 0.04 if cap else 0
        img = b.get("image")
        if img and Path(img).exists():
            pic = sl.shapes.add_picture(str(img), *self.r(x, y, w, h - ch))
            iw, ih = pic.image.size
            bw, bh = w * self.W, (h - ch) * self.H
            k = min(bw / iw, bh / ih)
            pic.width, pic.height = int(iw * k), int(ih * k)
            pic.left = int(x * self.W + (bw - pic.width) / 2)
            pic.top = int(y * self.H + (bh - pic.height) / 2)
        else:
            sh = self.box(sl, (x, y, w, h - ch), fill=s["slot"], line=s["line"], lw=0.75, dash=True)
            cm = "%.1f × %.1fcm" % (w * self.W / 360000, (h - ch) * self.H / 360000)
            self.put(sh, [b.get("slot", "그림 · 도면 자리"), {"t": cm, "size": f["note"]}], f["sub"], s["gray"], False, "c", "m")
        if cap:
            self.text(sl, (x, y + h - ch + 0.006, w, ch - 0.006), cap, f["note"] + 0.5, s["gray"], align="c", anchor="m")

    def b_numbers(self, sl, x, y, w, h, b):
        s, f = self.s, self.f
        items = b.get("items", [])[:LIMITS["numbers"]]
        if not items:
            return
        n = len(items)
        gap = 0.018
        cw = (w - gap * (n - 1)) / n
        hh = min(h, 0.30 if self.style == "form" else 0.36)
        for i, it in enumerate(items):
            xx = x + i * (cw + gap)
            if self.style == "form":
                self.box(sl, (xx, y, cw, hh), fill="F7FAFD", line=s["line"], lw=0.5)
                pad = 0.012
            else:
                self.line(sl, xx, y, xx + cw, y, s["navy"], 1.5)
                pad = 0.0
            self.text(sl, (xx + pad, y + hh * 0.07, cw - 2 * pad, hh * 0.2), it.get("label", ""), f["sub"], s["blue"], True,
                      align="c" if self.style == "form" else "l", anchor="m")
            tb = sl.shapes.add_textbox(*self.r(xx + pad, y + hh * 0.27, cw - 2 * pad, hh * 0.45))
            tf = tb.text_frame
            tf.word_wrap = False
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if self.style == "form" else PP_ALIGN.LEFT
            self.run(p, it.get("value", ""), f["num"], s["navy"], True)
            if it.get("unit"):
                self.run(p, it["unit"], f["unit"], s["navy"], True)
            self.text(sl, (xx + pad, y + hh * 0.74, cw - 2 * pad, hh * 0.22), it.get("note", ""), f["note"] + 1, s["gray"],
                      align="c" if self.style == "form" else "l", anchor="m")

    def b_flow(self, sl, x, y, w, h, b):
        s, f = self.s, self.f
        steps = b.get("steps", [])[:LIMITS["flow"]]
        if not steps:
            return
        n = len(steps)
        aw = 0.022
        cw = (w - aw * (n - 1)) / n
        hh = min(h, 0.34)
        th = hh * 0.3
        for i, st in enumerate(steps):
            xx = x + i * (cw + aw)
            title, desc = (st, "") if isinstance(st, str) else (st[0], st[1] if len(st) > 1 else "")
            if self.style == "form":
                hd = self.box(sl, (xx, y, cw, th), fill=s["navy"])
                self.put(hd, title, f["sub"] + 0.5, "FFFFFF", True, "c", "m", inset=0.004)
                bd = self.box(sl, (xx, y + th, cw, hh - th), fill="FFFFFF", line=s["line"], lw=0.5)
                self.put(bd, desc, f["sub"] - 0.5, s["ink"], False, "c", "m", inset=0.006)
            else:
                self.line(sl, xx, y, xx + cw, y, s["navy"], 1.5)
                self.text(sl, (xx, y + 0.012, cw, th * 0.6), "%02d" % (i + 1), f["sub"], s["accent"], True)
                self.text(sl, (xx, y + 0.012 + th * 0.55, cw, th), title, f["body"], s["ink"], True)
                self.text(sl, (xx, y + 0.02 + th * 1.5, cw, hh - th * 1.5), desc, f["sub"], "3D4852")
            if i < n - 1:
                self.text(sl, (xx + cw, y, aw, th if self.style == "form" else hh * 0.3), "▶", f["note"] + 1,
                          s["blue"], align="c", anchor="m")

    def b_note(self, sl, x, y, w, h, b):
        self.text(sl, (x, y, w, h), b.get("text", ""), self.f["note"] + 0.5, self.s["gray"], anchor="m")

    FIXED_H = {"head": 0.05, "note": 0.04}

    def blocks(self, sl, cols, ratio, top, bottom):
        mx = self.s["mx"]
        gap = 0.022
        n = len(cols)
        ratio = (list(ratio or []) + [1] * n)[:n]
        tot = float(sum(ratio))
        usable = 1 - 2 * mx - gap * (n - 1)
        x = mx
        for ci, col in enumerate(cols):
            w = usable * ratio[ci] / tot
            fixed = sum(self.FIXED_H.get(b.get("type"), 0) for b in col)
            flex = [b for b in col if b.get("type") not in self.FIXED_H]
            vgap = 0.014
            room = (bottom - top) - fixed - vgap * max(len(col) - 1, 0)
            wsum = float(sum(b.get("h", 1) for b in flex)) or 1.0
            y = top
            for b in col:
                t = b.get("type")
                hh = self.FIXED_H.get(t) or room * b.get("h", 1) / wsum
                fn = getattr(self, "b_" + str(t), None)
                if fn is None:
                    self.warn.append("모르는 블록 종류 : %s" % t)
                else:
                    fn(sl, x, y, w, hh, b)
                y += hh + vgap
            x += w + gap

    # ---- 장 -----------------------------------------------------------------
    def num(self, i):
        return ROMAN[i - 1] if self.style == "form" and i <= len(ROMAN) else "%02d" % i

    def cover(self):
        sp, s = self.spec, self.s
        sl = self.prs.slides.add_slide(self.L_cover)
        ct, st = sl.placeholders[0], sl.placeholders[1]
        if self.style == "form":
            ct.text = sp.get("title", "[과업명]")
            st.text = sp.get("kind", "[보고 종류]")
            if len(st.text) <= 6 and " " not in st.text:  # 짧은 이름은 띄어 쓰지 않고 글자 간격으로 넓힌다
                for r in st.text_frame.paragraphs[0].runs:
                    r._r.get_or_add_rPr().set("spc", "2400")
            self.text(sl, (0.2, 0.63, 0.6, 0.05), sp.get("date", "[보고 일자]"), 15, s["gray"], True, "c", "m")
            self.text(sl, (s["mx"], 0.875, 0.45, 0.06), sp.get("client", "[발주처]"), 13, s["ink"], True, anchor="m")
            self.text(sl, (0.51, 0.875, 0.45, 0.06), sp.get("org", "[수행사]"), 13, s["ink"], True, "r", "m")
        else:
            ct.text = sp.get("title", "[과업명]")
            st.text = sp.get("kind", "[보고 종류]")
            self.text(sl, (0.07, 0.64, 0.6, 0.05), sp.get("date", "[보고 일자]"), 15, "D7E2E3", anchor="m")
            self.text(sl, (0.07, 0.86, 0.45, 0.05), sp.get("client", "[발주처]"), 13, "FFFFFF", True, anchor="m")
            self.text(sl, (0.48, 0.86, 0.45, 0.05), sp.get("org", "[수행사]"), 13, "FFFFFF", True, "r", "m")

    def contents(self, pages):
        s, f = self.s, self.f
        sl = self.prs.slides.add_slide(self.L_body)
        sl.shapes.title.text = "목차"
        chs = self.spec.get("chapters", [])
        n = max(len(chs), 1)
        top, bot = (0.26, 0.86)
        rh = min((bot - top) / n, 0.11)
        x0, x1 = (0.2, 0.8) if self.style == "form" else (s["mx"], 0.7)
        if self.style == "form":  # 목차에는 장 번호 칸이 없으므로 제목을 왼쪽 끝에 붙인다
            t, lt = sl.shapes.title, self.L_body.placeholders[0]
            t.left, t.top, t.width, t.height = int(s["mx"] * self.W), lt.top, lt.width, lt.height
        for i, ch in enumerate(chs):
            y = top + i * rh
            self.text(sl, (x0, y, 0.07, rh * 0.8), self.num(i + 1), f["title"] - 2, s["navy"] if self.style == "form" else s["accent"],
                      True, anchor="m")
            self.text(sl, (x0 + 0.075, y, x1 - x0 - 0.15, rh * 0.8), ch.get("title", ""), f["body"] + 4, s["ink"], True, anchor="m")
            self.text(sl, (x1 - 0.07, y, 0.07, rh * 0.8), str(pages[i]), f["body"] + 2, s["gray"], True, "r", "m")
            self.line(sl, x0, y + rh * 0.86, x1, y + rh * 0.86, s["line"], 0.5)

    def divider(self, i, ch):
        s, f = self.s, self.f
        sl = self.prs.slides.add_slide(self.L_plain)
        self.text(sl, (0.07, 0.24, 0.3, 0.2), self.num(i), 80, s["accent"], True, anchor="b")
        self.line(sl, 0.07, 0.47, 0.19, 0.47, s["navy"], 2.25)
        self.text(sl, (0.07, 0.5, 0.86, 0.12), ch.get("title", ""), 36, s["ink"], True, anchor="m")
        names = [x.get("title") or x.get("t", "") for x in ch.get("slides", [])]
        self.text(sl, (0.07, 0.64, 0.6, 0.26), names[:6], f["body"], s["gray"], gap=4)

    def page(self, i, ch, sd, no):
        s, f = self.s, self.f
        mx = s["mx"]
        sl = self.prs.slides.add_slide(self.L_body)
        title = sd.get("title") or sd.get("t", "")
        sl.shapes.title.text = title
        if self.style == "form":
            nb = self.box(sl, (0.04, 0.045, 0.062, 0.10), fill=s["navy"])
            self.put(nb, self.num(i), 26, "FFFFFF", True, "c", "m")
            self.text(sl, (0.115, 0.045, 0.7, 0.033), ch.get("title", ""), f["ch"], s["blue"], True, anchor="m")
        else:
            self.text(sl, (mx, 0.058, 0.8, 0.035), [{"t": "%s   %s" % (self.num(i), ch.get("title", ""))}], f["ch"], s["accent"], True,
                      anchor="m")
        top = s["body_y"]
        if sd.get("lead"):
            lh = top - s["lead_y"] - 0.012
            if self.style == "form":
                self.text(sl, (mx, s["lead_y"], 1 - 2 * mx, lh), "▸ " + sd["lead"], f["lead"], s["navy"], True, anchor="m")
            else:
                self.text(sl, (mx, s["lead_y"], 1 - 2 * mx, lh), sd["lead"], f["lead"], s["blue"], anchor="m")
        else:
            top = s["lead_y"] + 0.01
        bottom = s["body_b"]
        if sd.get("take"):
            bottom = s["take_y"] - 0.018
            if self.style == "form":
                tk = self.box(sl, (mx, s["take_y"], 1 - 2 * mx, s["take_h"]), fill=s["navy"])
                self.put(tk, re.sub(r"\{\{|\}\}", "", sd["take"]), f["take"], "FFFFFF", True, "c", "m")
            else:
                self.line(sl, mx, s["take_y"], 1 - mx, s["take_y"], s["accent"], 1.5)
                self.text(sl, (mx, s["take_y"] + 0.006, 1 - 2 * mx, s["take_h"]), "▸ " + sd["take"], f["take"], s["ink"], True,
                          anchor="m")
        if sd.get("source"):
            self.text(sl, (mx, s["src_y"], 1 - 2 * mx, 0.03), "자료 : " + sd["source"], f["note"], s["gray"], anchor="m")
        self.blocks(sl, sd.get("cols", []), sd.get("ratio"), top, bottom)
        self.lint(no, title, sd)

    def lint(self, no, title, sd):
        def add(msg):
            self.warn.append("%d장 「%s」 : %s" % (no, title, msg))

        if len(title) > LIMITS["title"]:
            add("제목 %d자(한도 %d자)" % (len(title), LIMITS["title"]))
        for k, nm in (("lead", "요지"), ("take", "결론")):
            if len(sd.get(k, "")) > LIMITS[k]:
                add("%s %d자(한도 %d자)" % (nm, len(sd[k]), LIMITS[k]))
        chars = len(sd.get("lead", "")) + len(sd.get("take", ""))
        for col in sd.get("cols", []):
            for b in col:
                chars += len(json.dumps(b, ensure_ascii=False)) - 30 if b.get("type") != "figure" else 0
                if b.get("type") == "table":
                    if len(b.get("rows", [])) > self.s["max_rows"]:
                        add("표 %d줄(한도 %d줄) → 장을 나눈다" % (len(b["rows"]), self.s["max_rows"]))
                    if len(b.get("head", [])) > self.s["max_cols"]:
                        add("표 %d칸(한도 %d칸)" % (len(b["head"]), self.s["max_cols"]))
                if b.get("type") == "numbers" and len(b.get("items", [])) > LIMITS["numbers"]:
                    add("큰 숫자는 %d개까지" % LIMITS["numbers"])
                if b.get("type") == "flow" and len(b.get("steps", [])) > LIMITS["flow"]:
                    add("흐름은 %d단계까지" % LIMITS["flow"])
        if chars > self.s["max_chars"] * 1.25:
            add("글이 많다(약 %d자, 기준 %d자) → 장을 나누거나 줄인다" % (chars, self.s["max_chars"]))

    def build(self):
        chs = self.spec.get("chapters", [])
        div = load_types()["styles"][self.style]["divider"]
        pages, no = [], 3
        for ch in chs:
            pages.append(no)
            no += len(ch.get("slides", [])) + (1 if div else 0)
        self.cover()
        self.contents(pages)
        no = 2
        for i, ch in enumerate(chs, 1):
            if div:
                no += 1
                self.divider(i, ch)
            for sd in ch.get("slides", []):
                no += 1
                self.page(i, ch, sd, no)
        return self

    def save(self, out):
        buf = io.BytesIO()
        self.prs.save(buf)
        src = zipfile.ZipFile(io.BytesIO(buf.getvalue()))
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:  # 내용이 같으면 파일도 같게
            for info in src.infolist():
                zi = zipfile.ZipInfo(info.filename, (2026, 1, 1, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                z.writestr(zi, src.read(info.filename))
        return out


# ---- 유형 뼈대(빈 템플릿)에 넣는 자리 글 ------------------------------------
def preset(p):
    fig = {"type": "figure"}
    bl = lambda *a: {"type": "bullets", "items": list(a)}  # noqa: E731
    hd = lambda t: {"type": "head", "text": t}  # noqa: E731
    P = {
        "overview": {"ratio": [11, 9], "cols": [
            [hd("과업 개요"), {"type": "kv", "rows": [["과업명", "[과업명]"], ["과업 목적", "[과업 목적 한 줄]"], ["과업 기간", "[착수일 ~ 준공일(○○일)]"],
                                                   ["과업 범위", "[공간 범위 · 내용 범위]"], ["수행사", "[수행사]"]]}],
            [hd("과업 대상지"), dict(fig, slot="위치도 자리", caption="〈그림〉 과업 대상지 위치도")]]},
        "split": {"ratio": [1, 1], "cols": [
            [hd("[소제목]"), bl("[핵심 내용 한 줄]", ["[근거 · 수치]", 1], "[핵심 내용 한 줄]", ["[근거 · 수치]", 1], "[핵심 내용 한 줄]")],
            [hd("[그림 제목]"), dict(fig, caption="〈그림〉 [그림 제목]")]]},
        "tablefig": {"ratio": [11, 9], "cols": [
            [hd("[표 제목]"), {"type": "table", "head": ["구분", "[항목]", "[항목]", "비고"],
                               "rows": [["[구분]", "", "", ""], ["[구분]", "", "", ""], ["[구분]", "", "", ""], ["계", "", "", ""]]},
             {"type": "note", "text": "※ [기준 연도 · 단위 · 출처]"}],
            [hd("[그림 제목]"), dict(fig, caption="〈그림〉 [그림 제목]")]]},
        "table": {"cols": [[hd("[표 제목]"), {"type": "table", "head": ["구분", "[항목]", "[항목]", "[항목]", "비고"],
                                             "rows": [["[구분]", "", "", "", ""], ["[구분]", "", "", "", ""], ["[구분]", "", "", "", ""],
                                                      ["[구분]", "", "", "", ""], ["계", "", "", "", ""]]},
                            {"type": "note", "text": "※ [기준 연도 · 단위 · 출처]"}]]},
        "compare": {"cols": [[hd("대안 비교"), {"type": "table", "hi_col": 2, "widths": [2, 3, 3, 3],
                                               "head": ["구분", "1안 [이름]", "2안 [이름] (선정)", "3안 [이름]"],
                                               "rows": [["개요", "", "", ""], ["장점", "", "", ""], ["단점", "", "", ""],
                                                        ["사업비", "", "", ""], ["검토 결과", "", "선정", ""]]}]],
                    "take": "[선정안] 선정 : [선정 사유 한 줄]"},
        "flow": {"cols": [[hd("[절차 이름]"), {"type": "flow", "steps": [["[1단계]", "[하는 일]"], ["[2단계]", "[하는 일]"], ["[3단계]", "[하는 일]"],
                                                                   ["[4단계]", "[하는 일]"]]},
                           bl("[단계별 유의사항]", "[단계별 유의사항]")]]},
        "numbers": {"cols": [[{"type": "numbers", "items": [{"label": "[지표]", "value": "00", "unit": "[단위]", "note": "[기준 · 비교]"},
                                                         {"label": "[지표]", "value": "00", "unit": "[단위]", "note": "[기준 · 비교]"},
                                                         {"label": "[지표]", "value": "00", "unit": "[단위]", "note": "[기준 · 비교]"}]},
                              bl("[숫자가 뜻하는 것 한 줄]", "[숫자가 뜻하는 것 한 줄]")]]},
        "schedule": {"cols": [[hd("예정공정표"), {"type": "schedule", "cols": [str(i) for i in range(1, 13)],
                                               "rows": [["[작업 1]", 1, 3], ["[작업 2]", 2, 6], ["[작업 3]", 5, 9], ["[작업 4]", 8, 11],
                                                        ["[보고 · 심의]", 12, 12, 1]]},
                               {"type": "note", "text": "※ 칸 숫자는 착수 후 개월. 붉은 칸은 보고 · 심의"}]]},
        "action": {"cols": [[hd("[위원 · 기관명]"), {"type": "table", "widths": [2, 6, 6, 1.6], "align": ["c", "l", "l", "c"],
                                                  "head": ["구분", "검토 의견", "조치계획", "반영"],
                                                  "rows": [["[분야]", "[의견 원문 요지]", "[조치 내용]", "반영"],
                                                           ["[분야]", "[의견 원문 요지]", "[조치 내용]", "부분 반영"],
                                                           ["[분야]", "[의견 원문 요지]", "[미반영 사유]", "미반영"]]}]]},
        "photos": {"ratio": [1, 1], "cols": [
            [hd("위성사진"), dict(fig, slot="위성사진 자리", caption="〈그림〉 [구간] 위성사진")],
            [hd("현장사진"), dict(fig, slot="현장사진 자리", h=1), dict(fig, slot="현장사진 자리", h=1)]]},
        "figure": {"cols": [[dict(fig, slot="도면 자리", caption="〈그림〉 [도면 제목]")]]},
        "issue": {"ratio": [1, 1], "cols": [
            [hd("현황 및 문제점"), bl("[현황 한 줄]", ["[수치 · 근거]", 1], "[문제점 한 줄]", ["[수치 · 근거]", 1])],
            [hd("검토 방향"), bl("[검토 방향 한 줄]", ["[방법 · 기준]", 1], "[검토 방향 한 줄]", ["[방법 · 기준]", 1])]],
                  "take": "[이 장의 결론 한 줄]"},
        "bullets2": {"ratio": [1, 1], "cols": [
            [hd("[소제목]"), bl("[내용 한 줄]", ["[세부]", 1], "[내용 한 줄]", ["[세부]", 1])],
            [hd("[소제목]"), bl("[내용 한 줄]", ["[세부]", 1], "[내용 한 줄]", ["[세부]", 1])]]},
        "org": {"ratio": [6, 5], "cols": [
            [hd("수행 조직"), dict(fig, slot="조직도 자리")],
            [hd("분야별 담당"), {"type": "table", "head": ["분야", "담당 업무"], "widths": [2, 5], "align": ["c", "l"],
                              "rows": [["[분야]", "[담당 업무]"], ["[분야]", "[담당 업무]"], ["[분야]", "[담당 업무]"], ["[분야]", "[담당 업무]"]]}]]},
        "request": {"cols": [[bl("[요청 · 결정 사항 1]", ["[필요한 까닭 · 기한]", 1], "[요청 · 결정 사항 2]", ["[필요한 까닭 · 기한]", 1],
                                 "[요청 · 결정 사항 3]", ["[필요한 까닭 · 기한]", 1])]]},
    }
    return json.loads(json.dumps(P.get(p, P["split"]), ensure_ascii=False))


PRESET_NAMES = [("overview", "개요 (라벨 · 값 + 위치도)"), ("split", "글 + 그림"), ("tablefig", "표 + 그림"), ("table", "표"),
                ("compare", "대안 비교"), ("issue", "쟁점 (현황 → 방향 → 결론)"), ("flow", "절차 흐름"), ("numbers", "큰 숫자"),
                ("schedule", "공정표"), ("action", "의견 조치계획"), ("photos", "사진대지"), ("figure", "도면 한 장"),
                ("bullets2", "두 단 글"), ("org", "조직"), ("request", "요청 · 결정 사항")]


def spec_catalog():
    slides = []
    for key, name in PRESET_NAMES:
        d = preset(key)
        d["title"] = name
        d.setdefault("lead", "[요지 : 이 장에서 말하려는 것 한 문장]")
        slides.append(d)
    return {"title": "장표 패턴 모음", "kind": "장표 패턴", "date": "[보고 일자]", "client": "[발주처]", "org": "[수행사]",
            "chapters": [{"title": "장표 패턴", "slides": slides}]}


def spec_from_type(t, a=None):
    sp = {"title": "[과업명]", "kind": t["kind"], "date": "[보고 일자]", "client": "[발주처]", "org": "[수행사]", "chapters": []}
    for ch in t["chapters"]:
        slides = []
        for sd in ch["slides"]:
            d = preset(sd["p"])
            d["title"] = sd["t"]
            d.setdefault("lead", sd.get("lead", "[요지 : 이 장에서 말하려는 것 한 문장]"))
            slides.append(d)
        sp["chapters"].append({"title": ch["title"], "slides": slides})
    for k in ("title", "client", "org", "date"):
        if a is not None and getattr(a, k, None):
            sp[k] = getattr(a, k)
    return sp


def make(spec, style, out):
    d = Deck(style, spec).build()
    path = d.save(out)
    return path, d.warn


def main():
    ap = argparse.ArgumentParser(description="장표(PPTX) 만들기")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--type")
    ap.add_argument("--spec")
    ap.add_argument("--style", choices=sorted(STYLES))
    ap.add_argument("--out")
    ap.add_argument("--all")
    ap.add_argument("--catalog", help="장표 패턴 모음을 만든다(파일 이름)")
    for k in ("title", "client", "org", "date"):
        ap.add_argument("--" + k)
    a = ap.parse_args()
    T = load_types()
    by = {t["key"]: t for t in T["types"]}
    if a.catalog:
        path, _ = make(spec_catalog(), a.style or "form", a.catalog)
        print("만듦 : %s" % path)
        return 0
    if a.list or not (a.type or a.spec or a.all):
        print("스타일")
        for k, v in T["styles"].items():
            print("  %-7s %s · %s · %s" % (k, v["name"], v["size"], v["use"]))
        print("유형")
        for t in T["types"]:
            n = sum(len(c["slides"]) for c in t["chapters"]) + 2
            print("  %-9s %s (%s, 권장 %s, 뼈대 %d장) : %s" % (t["key"], t["name"], t["pages"], t["style"], n, t["when"]))
        return 0
    if a.all:
        for t in T["types"]:
            for st in STYLES:
                p, _ = make(spec_from_type(t), st, Path(a.all) / ("%s_%s.pptx" % (t["key"], st)))
                print(p.name)
        return 0
    if a.spec:
        spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
        style = a.style or spec.get("style") or "form"
    else:
        if a.type not in by:
            print("모르는 유형 : %s (--list 로 확인)" % a.type)
            return 1
        spec = spec_from_type(by[a.type], a)
        style = a.style or by[a.type]["style"]
    out = a.out or ("%s_%s.pptx" % (a.type or Path(a.spec).stem, style))
    path, warn = make(spec, style, out)
    print("만듦 : %s (%s)" % (path, T["styles"][style]["name"]))
    for w in warn:
        print("  확인 : " + w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
