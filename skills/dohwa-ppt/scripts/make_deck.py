# -*- coding: utf-8 -*-
"""장표(PPTX)를 만든다. python-pptx 가 있어야 한다(pip install python-pptx).

    python make_deck.py --list                                   유형 · 스타일 보기
    python make_deck.py --type kickoff --style form --out a.pptx  유형 뼈대(빈 템플릿)
    python make_deck.py --spec deck.json --style form --out a.pptx  내용을 채운 장표
    python make_deck.py --all <폴더>                              모든 유형 × 스타일 템플릿
    python make_deck.py --catalog a.pptx --style form             장표 패턴 모음

스타일
    form    양식형  A4 가로. 빽빽한 인쇄 배포판(보고 · 심의 자료)
    design  디자인형  A4 가로. 발표 · 출력 겸용판(글씨 크게, 한 장 글 적게, 간지 있음)
두 스타일 모두 인쇄를 기준으로 A4 가로(27.5×19.05cm) 한 가지 쪽 크기를 쓴다.

내용 파일(deck.json)의 모양은 references/spec.md 에 있다.
"""
import argparse
import datetime
import io
import json
import math
import re
import sys
import zipfile
from pathlib import Path

try:
    from lxml import etree
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.dml import MSO_LINE, MSO_THEME_COLOR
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

# 회사 장표 양식의 뼈대(머리 띠 · 로마 숫자 블록 · 장별 색 · 「1.1」 소제목 탭 · 테두리 상자 · 바닥)를 따른다.
# 색 : 주색 남색 한 가지 + 장별 색 다섯(Ⅰ 자주 · Ⅱ 파랑 · Ⅲ 주황 · Ⅳ 초록 · Ⅴ 보라, Ⅵ 부터 되풀이).
# 장별 색은 테마 강조색 1~5 에 넣고 도형은 테마 색으로 칠한다(테마만 바꾸면 모든 장이 따라 바뀜).
CHAPTER = ["B23A62", "2F6FC0", "D9782F", "5E9E2E", "6A4FC4"]
THEME_CH = ["ACCENT_1", "ACCENT_2", "ACCENT_3", "ACCENT_4", "ACCENT_5"]
PALETTE = {"ink": "1F2329", "navy": "1F315F", "blue": "1F5FBF", "pale": "E3E9F3", "line": "B3BDCB",
           "accent": "C00000", "gray": "5F6673", "slot": "E9ECEF", "band": "E9EBEF", "first": "E6E9EE",
           "bar": "6F8FC9"}
# 인쇄 기준 : 가장 작은 글씨 9pt, 옅은 바탕은 흑백 인쇄에서도 흰 바탕과 구분되는 밝기(밝기 약 93% 이하),
# 글 · 표 · 그림은 쪽 가장자리 5mm(프린터가 못 찍는 곳) 안으로 들어가지 않게 둔다(띠 · 선 같은 꾸밈만 끝까지).
A4 = (9906000, 6858000)
STYLES = {
    "form": dict(PALETTE, **{
        "size": A4,
        # ch = 머리 띠의 장 이름, title = 소제목 탭 옆 제목
        "f": {"ch": 24, "num_blk": 30, "tab": 12, "title": 18, "lead": 14, "head": 14, "body": 12, "sub": 11,
              "table": 10.5, "kv": 11, "note": 9, "take": 13, "num": 30, "unit": 14, "foot": 9},
        "mx": 0.035, "band_y": (0.026, 0.147), "blk_w": 0.099, "logo": (0.82, 0.034, 0.145, 0.056),
        "tab_y": 0.163, "tab_h": 0.05, "tab_w": 0.07, "lead_y": 0.226, "body_y": 0.282, "body_b": 0.9,
        "take_y": 0.835, "take_h": 0.056, "src_y": 0.9, "box": True,
        "max_chars": 600, "max_rows": 10, "max_cols": 8,
    }),
    # 같은 A4 쪽 · 같은 뼈대의 발표 · 출력 겸용판 : 글씨 크게, 한 장 글 적게, 상자 적게, 간지 있음
    "design": dict(PALETTE, **{
        "size": A4,
        "f": {"ch": 26, "num_blk": 32, "tab": 13, "title": 20, "lead": 16, "head": 16, "body": 16, "sub": 14,
              "table": 12.5, "kv": 14, "note": 10, "take": 16, "num": 44, "unit": 18, "foot": 10},
        "mx": 0.035, "band_y": (0.026, 0.147), "blk_w": 0.099, "logo": (0.82, 0.034, 0.145, 0.056),
        "tab_y": 0.163, "tab_h": 0.055, "tab_w": 0.07, "lead_y": 0.232, "body_y": 0.297, "body_b": 0.89,
        "take_y": 0.818, "take_h": 0.06, "src_y": 0.89, "box": False,
        "max_chars": 260, "max_rows": 6, "max_cols": 5,
    }),
}
LIMITS = {"title": 28, "lead": 70, "take": 70, "numbers": 4, "flow": 6}
# 블록 안에서 화면에 글로 나오는 키. widths · align · hi_col · size · h · label_w · image · slot · type 같은 설정은 세지 않는다
SHOWN = ("text", "items", "rows", "head", "steps", "caption", "label", "value", "unit", "note", "cols")


def visible_chars(v):
    """화면에 나오는 글자 수(check_deck.py 처럼 문단 앞뒤 띄어쓰기는 빼고 센다). 숫자 설정 · 키 이름은 세지 않는다."""
    if isinstance(v, str):
        return len(re.sub(r"\{\{|\}\}|\[\[|\]\]", "", v).strip())
    if isinstance(v, (list, tuple)):
        return sum(visible_chars(x) for x in v)
    if isinstance(v, dict):
        return sum(visible_chars(v[k]) for k in SHOWN if k in v and not (k == "cols" and v.get("type") != "schedule"))
    return 0


def rgb(h):
    return RGBColor.from_string(h)


def emu(v):
    """EMU 값(실수)을 정수로 한 번만 반올림한다. 소수 넷째 자리에서 먼저 끊어 판마다 다른 실수 끝자리를 지운다."""
    return int(math.floor(round(v, 4) + 0.5))


def paint(cf, c):
    """색 지정. "ACCENT_1" 처럼 적으면 테마 색(장별 색), 아니면 RGB."""
    if str(c).startswith("ACCENT_"):
        cf.theme_color = getattr(MSO_THEME_COLOR, c)
    else:
        cf.rgb = rgb(c)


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
        self.cc = THEME_CH[0]  # 지금 그리는 장의 색
        self._pages = []
        self._theme()
        self._layouts()

    # ---- 바탕 -------------------------------------------------------------
    def _theme(self):
        part = self.prs.slide_master.part.part_related_by(RT.THEME)
        x = part.blob.decode("utf-8")
        s = self.s
        pairs = [("dk2", s["navy"]), ("lt2", s["pale"]), ("accent6", s["navy"]), ("hlink", s["blue"])]
        pairs += [("accent%d" % (i + 1), c) for i, c in enumerate(CHAPTER)]
        for tag, val in pairs:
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
        # 표지 · 본문(머리 띠 + 바닥) · 목차 · 간지(Contents 머리)
        self.L_cover, self.L_body, self.L_plain = lays[0], lays[5], lays[2]
        keep = (self.L_cover, self.L_body, self.L_plain)
        for lay in lays:
            if lay not in keep:
                m.slide_layouts.remove(lay)
        for lay, name in zip(keep, ("표지", "본문", "목차 · 간지")):
            lay._element.cSld.set("name", name)
            for ph in list(lay.placeholders):
                if ph.placeholder_format.type in (PP_PLACEHOLDER.DATE, PP_PLACEHOLDER.FOOTER, PP_PLACEHOLDER.SLIDE_NUMBER):
                    ph._element.getparent().remove(ph._element)
        sec_body = [ph for ph in self.L_plain.placeholders if ph.placeholder_format.idx != 0]
        for ph in sec_body:
            ph._element.getparent().remove(ph._element)
        s, f = self.s, self.f
        mx = s["mx"]
        y0, y1 = s["band_y"]
        bw = s["blk_w"]
        # 본문 : 머리 띠(옅은 회색 단색) · 장 번호 블록 자리 · 발주처 로고 자리 · 바닥(과업명 · 쪽 번호 · 짧은 선)
        tx = mx + s["tab_w"] + 0.014
        self._ph(self.L_body.placeholders[0], (tx, s["tab_y"], 1 - mx - tx, s["tab_h"]), f["title"], s["ink"], True)

        def body_deco(sl):
            self.box(sl, (bw, y0, 1 - bw, y1 - y0), fill=s["band"])
            self.text(sl, (mx, 0.936, 0.7, 0.032), self.spec.get("title", ""), f["foot"], s["gray"], anchor="m")
            self._pageno(sl, (1 - mx - 0.1, 0.936, 0.1, 0.032))
            self.line(sl, 1 - mx - 0.035, 0.982, 1, 0.982, s["navy"], 1.0)

        self._decorate(self.L_body, body_deco)
        self._logo_slot(self.L_body, s["logo"])
        # 목차 · 간지 : 「Contents」 머리 + 선
        self._ph(self.L_plain.placeholders[0], (mx, 0.065, 0.6, 0.12), f["ch"] + 16, s["navy"], True)

        def plain_deco(sl):
            self.line(sl, mx, 0.2, 1 - mx, 0.2, s["navy"], 1.0)

        self._decorate(self.L_plain, plain_deco)
        # 표지 : 과업명 · 보고 종류 · 일자, 바닥 띠에 발주처(왼쪽) · 수행사(오른쪽)
        ct, st = self.L_cover.placeholders[0], self.L_cover.placeholders[1]
        big = 1.0 if self.style == "form" else 1.1
        self._ph(ct, (0.06, 0.235, 0.88, 0.09), 28 * big, s["navy"], True, "ctr")
        self._ph(st, (0.06, 0.33, 0.88, 0.15), 54 * big, s["ink"], True, "ctr")

        def cover_deco(sl):
            n = len(CHAPTER)
            seg = 0.05
            x0 = 0.5 - seg * n / 2
            for i in range(n):  # 장별 색 다섯을 한 줄로 : 이 양식의 표지 표식
                self.box(sl, (x0 + i * seg, 0.505, seg, 0.007), theme=THEME_CH[i])
            self.box(sl, (0, 0.905, 1, 0.095), fill=s["band"])

        self._decorate(self.L_cover, cover_deco, front=False)

    def _logo_slot(self, layout, rect):
        """발주처 로고 자리. 그림 자리표시자라 비워 두면 인쇄 · 발표 때 보이지 않는다. 배치(마스터 보기)에서 이 자리에 로고를 넣는다."""
        x, y, w, h = self.r(*rect)
        sp = etree.fromstring(
            '<p:sp xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            '<p:nvSpPr><p:cNvPr id="90" name="발주처 로고 자리"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
            '<p:nvPr><p:ph type="pic" sz="quarter" idx="20"/></p:nvPr></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm></p:spPr>'
            '<p:txBody><a:bodyPr anchor="ctr"/><a:lstStyle><a:lvl1pPr algn="r"><a:buNone/>'
            '<a:defRPr sz="1000"><a:solidFill><a:srgbClr val="%s"/></a:solidFill></a:defRPr></a:lvl1pPr></a:lstStyle>'
            '<a:p><a:r><a:rPr lang="ko-KR"/><a:t>[발주처 로고]</a:t></a:r></a:p></p:txBody></p:sp>'
            % (x, y, w, h, self.s["gray"]))
        layout.shapes._spTree.append(sp)
        for i, c in enumerate(layout.shapes._spTree.iter(qn("p:cNvPr")), 1):
            c.set("id", str(i))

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
        d = etree.SubElement(lvl, qn("a:defRPr"), sz=str(emu(size * 100)), b="1" if bold else "0")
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
        """비율 → EMU. 시작 · 끝 좌표를 반올림하고 너비 = 끝 − 시작."""
        x0, y0 = emu(x * self.W), emu(y * self.H)
        return x0, y0, emu((x + w) * self.W) - x0, emu((y + h) * self.H) - y0

    def _plain(self, sh):
        st = sh._element.find(qn("p:style"))
        if st is not None:
            sh._element.remove(st)

    def box(self, sl, rect, fill=None, line=None, lw=0.75, dash=False, round_=False, theme=None):
        sh = sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if round_ else MSO_SHAPE.RECTANGLE, *self.r(*rect))
        self._plain(sh)
        if round_:
            sh.adjustments[0] = 0.12
        fill = theme or fill
        if fill:
            sh.fill.solid()
            paint(sh.fill.fore_color, fill)
        else:
            sh.fill.background()
        if line:
            paint(sh.line.color, line)
            sh.line.width = Pt(lw)
            if dash:
                sh.line.dash_style = MSO_LINE.DASH
        else:
            sh.line.fill.background()
        return sh

    def line(self, sl, x1, y1, x2, y2, color, lw=0.75):
        c = sl.shapes.add_connector(1, emu(x1 * self.W), emu(y1 * self.H), emu(x2 * self.W), emu(y2 * self.H))
        self._plain(c)
        paint(c.line.color, color)
        c.line.width = Pt(lw)
        return c

    def run(self, p, s, size, color, bold=False):
        """{{ }} 로 감싼 곳은 빨강 강조 · 굵게, [[ ]] 로 감싼 곳은 파랑 강조 · 굵게."""
        parts = re.split(r"(\{\{.+?\}\}|\[\[.+?\]\])", str(s))
        for part in parts:
            if not part:
                continue
            hi = None
            if part.startswith("{{") and part.endswith("}}"):
                part, hi = part[2:-2], self.s["accent"]
            elif part.startswith("[[") and part.endswith("]]"):
                part, hi = part[2:-2], self.s["blue"]
            r = p.add_run()
            r.text = part
            r.font.size = Pt(size)
            r.font.bold = bold or bool(hi)
            paint(r.font.color, hi or color)
            r.font.name = FONT
            rp = r._r.get_or_add_rPr()
            ea = rp.find(qn("a:ea"))
            if ea is None:
                ea = etree.SubElement(rp, qn("a:ea"))
            ea.set("typeface", FONT)

    def put(self, sh, lines, size, color, bold=False, align="l", anchor="t", inset=0.0, gap=0):
        tf = sh.text_frame
        tf.word_wrap = True
        m = emu(inset * self.W)
        tf.margin_left = tf.margin_right = m
        tf.margin_top = tf.margin_bottom = emu(m * 0.5)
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

    # ---- 글 높이 어림 -------------------------------------------------------
    @staticmethod
    def _em(t):
        """글자 폭의 합(전각 = 1). 한글 · 기호는 1, 영문 · 숫자 · 띄어쓰기는 0.55."""
        t = re.sub(r"\{\{|\}\}|\[\[|\]\]", "", str(t))
        return math.fsum(1.0 if ord(c) >= 0x2E80 or c in "□○■▸→·※〈〉" else 0.55 for c in t)

    def _lines(self, t, size, width):
        """width(쪽 너비 비) 안에 size(pt) 글이 몇 줄이 되는지 어림한다."""
        avail = max(width * self.W / 12700.0, size)  # pt
        return sum(max(1, -(-emu(self._em(part) * size * 100) // emu(avail * 100))) for part in str(t).split("\n"))

    def _pt(self, pt):
        """pt → 쪽 높이 비"""
        return pt * 12700.0 / self.H

    # ---- 블록 ---------------------------------------------------------------
    # 블록 그리기 함수는 실제로 쓴 높이(쪽 높이 비)를 돌려준다. 다음 블록은 그 바로 아래에서 시작한다.
    def b_head(self, sl, x, y, w, h, b):
        """소소제목 : 장 색의 작은 사각 표식 + 굵은 글(회사 양식의 단계 표식 아이콘 자리)."""
        s, f = self.s, self.f
        kh = 0.02  # 표식 높이(쪽 높이 비) = 약 0.38cm 정사각형
        kw = kh * self.H / self.W
        self.box(sl, (x + 0.002, y + (h - kh) / 2, kw, kh), theme=self.cc)
        self.text(sl, (x + kw + 0.011, y, w - kw - 0.011, h), b["text"], f["head"], s["ink"], bold=True, anchor="m")
        return h

    def b_bullets(self, sl, x, y, w, h, b):
        """글. 양식형은 옅은 선의 테두리 상자 안에 □ → ○ → - 차례로 쓴다(회사 양식의 본문 상자)."""
        s, f = self.s, self.f
        marks = ["□ ", "○ ", "- ", "· "] if self.style == "form" else ["", "· ", "- ", "· "]
        boxed = s["box"] and not b.get("plain")
        px, py = (0.014, 0.018) if boxed else (0.0, 0.0)
        iw = w - 2 * px
        items = []
        used = 0.0
        for it in b.get("items", []):
            t, lv = (it, 0) if isinstance(it, str) else (it[0], int(it[1]))
            lv = max(0, min(lv, 3))
            size = f["body"] if lv == 0 else f["sub"]
            hang = emu(12700 * size * (1.45 if marks[lv] else 0))
            inner = iw - (12700 * 14 * lv + hang) / self.W
            used += self._pt(self._lines(t, size, inner) * size * 1.2 * 1.12 + (5 if lv == 0 else 3))
            items.append((t, lv, size, hang))
        used = min(h - 2 * py, used * 1.08) if boxed else min(h, used * 1.08)
        if boxed:
            bx = self.box(sl, (x, y, w, used + 2 * py), fill="FFFFFF", line=s["line"], lw=0.75, round_=True)
            bx.adjustments[0] = round(43200.0 / min(w * self.W, (used + 2 * py) * self.H), 4)  # 모서리 반지름 약 0.12cm
        tb = sl.shapes.add_textbox(*self.r(x + px, y + py, iw, used))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        for i, (t, lv, size, hang) in enumerate(items):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            pp = p._p.get_or_add_pPr()
            pp.set("marL", str(emu(12700 * 14 * lv) + hang))
            pp.set("indent", str(-hang))
            p.space_after = Pt(5 if lv == 0 else 3)
            p.line_spacing = 1.12
            bold = lv == 0 and self.style == "design"
            self.run(p, marks[lv] + t, size, s["ink"] if lv == 0 else "3D4852", bold)
        return used + 2 * py

    def b_kv(self, sl, x, y, w, h, b):
        s, f = self.s, self.f
        rows = b.get("rows", [])
        if not rows:
            return 0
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
                self.text(sl, (x, yy, lw, rh - gap), k, f["kv"] - 1, s["navy"], True, anchor="m")
                self.line(sl, x, yy + rh - gap, x + w, yy + rh - gap, s["line"], 0.5)
            self.text(sl, (x + lw + 0.012, yy, w - lw - 0.012, rh - gap), v, f["kv"], s["ink"], anchor="m")
        return rh * len(rows) - gap

    def _cell(self, c, t, size, color, bold=False, fill=None, align="c", sides="LRTB", lc=None, lw=6350):
        tf = c.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
        self.run(p, t, size, color, bold)
        if not p.runs:  # 빈 칸도 글씨 크기를 지킨다
            ep = p._p.get_or_add_endParaRPr()
            ep.set("sz", str(emu(size * 100)))
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        c.margin_left = c.margin_right = emu(0.006 * self.W)
        c.margin_top = c.margin_bottom = emu(0.004 * self.H)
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
        return self._table(sl, x, y, w, h, b)[1]

    def _table(self, sl, x, y, w, h, b):
        """표를 그리고 (표, 쓴 높이) 를 돌려준다. 긴 글이 든 줄은 줄 수만큼 높게 잡는다."""
        s, f = self.s, self.f
        head, rows = b.get("head", []), b.get("rows", [])
        nc = max([len(head)] + [len(r) for r in rows] + [1])
        nr = len(rows) + (1 if head else 0)
        if not nr:
            return None, 0
        size = b.get("size", f["table"])
        rh = min(h / nr, 0.075 if self.style == "form" else 0.095)
        ws = b.get("widths") or [1] * nc
        ws = (list(ws) + [1] * nc)[:nc]
        tot = math.fsum(ws)
        cws = [w * ws[i] / tot for i in range(nc)]
        hs = []
        for row in ([head] if head else []) + list(rows):
            ln = max([self._lines(t, size, cws[j] - 0.012) for j, t in enumerate(row[:nc]) if str(t)] + [1])
            hs.append(max(rh, self._pt(ln * size * 1.2) + 0.008 + 0.004))
        gf = sl.shapes.add_table(nr, nc, *self.r(x, y, w, math.fsum(hs)))
        tbl = gf.table
        tbl.first_row = bool(head)
        tbl.horz_banding = False
        edge = [emu(x * self.W)]
        for i in range(nc):  # 칸 끝 좌표를 반올림하고 너비 = 끝 − 시작
            edge.append(emu((x + math.fsum(cws[:i + 1])) * self.W))
            tbl.columns[i].width = edge[-1] - edge[-2]
        for i in range(nr):
            tbl.rows[i].height = emu(hs[i] * self.H)
        hi = b.get("hi_col")
        aligns = b.get("align") or []
        form = self.style == "form"
        r0 = 0
        if head:
            for j in range(nc):
                t = head[j] if j < len(head) else ""
                # 머리 줄은 두 스타일 모두 남색 바탕 흰 굵은 글(회사 양식의 표 머리)
                self._cell(tbl.cell(0, j), t, size, "FFFFFF", True, fill=s["navy"], lc="FFFFFF" if form else s["navy"])
            r0 = 1
        for i, row in enumerate(rows):
            for j in range(nc):
                t = row[j] if j < len(row) else ""
                al = aligns[j] if j < len(aligns) else ("c" if form else "l")
                fill = s["pale"] if hi is not None and j == hi else None
                if form and j == 0 and b.get("first_col", True):
                    fill = fill or s["first"]
                bold = (hi is not None and j == hi) or (j == 0 and b.get("first_col", True))
                self._cell(tbl.cell(r0 + i, j), t, size, s["ink"], bold, fill=fill, align=al,
                           sides="LRTB" if form else "B")
        return tbl, math.fsum(hs)

    def b_schedule(self, sl, x, y, w, h, b):
        s = self.s
        cols = b.get("cols") or [str(i) for i in range(1, 13)]
        rows = b.get("rows", [])
        head = [b.get("label", "구분")] + [str(c) for c in cols]
        tbl, used = self._table(sl, x, y, w, h, {"head": head, "rows": [[r[0]] + [""] * len(cols) for r in rows],
                                                  "widths": [b.get("label_w", 4)] + [1] * len(cols), "align": ["l"]})
        if tbl is None:
            return 0
        for i, r in enumerate(rows):
            a, z = int(r[1]), int(r[2])
            for j in range(a, z + 1):
                if 1 <= j <= len(cols):
                    c = tbl.cell(i + 1, j)
                    c.fill.solid()
                    paint(c.fill.fore_color, s["bar"] if not (len(r) > 3 and r[3]) else s["accent"])
        return used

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
            pic.width, pic.height = emu(iw * k), emu(ih * k)
            pic.left = emu(x * self.W + (bw - pic.width) / 2)
            pic.top = emu(y * self.H + (bh - pic.height) / 2)
        else:
            sh = self.box(sl, (x, y, w, h - ch), fill=s["slot"], line=s["line"], lw=0.75, dash=True)
            cm = "%.1f × %.1fcm" % (w * self.W / 360000, (h - ch) * self.H / 360000)
            self.put(sh, [b.get("slot", "그림 · 도면 자리"), {"t": cm, "size": f["note"]}], f["sub"], s["gray"], False, "c", "m")
        if cap:
            self.text(sl, (x, y + h - ch + 0.006, w, ch - 0.006), cap, f["note"], s["gray"], align="c", anchor="m")
        return h

    def b_numbers(self, sl, x, y, w, h, b):
        s, f = self.s, self.f
        items = b.get("items", [])[:LIMITS["numbers"]]
        if not items:
            return 0
        n = len(items)
        gap = 0.018
        cw = (w - gap * (n - 1)) / n
        hh = min(h, 0.30 if self.style == "form" else 0.36)
        for i, it in enumerate(items):
            xx = x + i * (cw + gap)
            if self.style == "form":
                bx = self.box(sl, (xx, y, cw, hh), fill="FFFFFF", line=s["line"], lw=0.75, round_=True)
                bx.adjustments[0] = 0.04
                self.line(sl, xx + cw * 0.35, y, xx + cw * 0.65, y, s["navy"], 2.25)
                pad = 0.012
            else:
                self.line(sl, xx, y, xx + cw, y, s["line"], 0.75)
                self.line(sl, xx, y, xx + cw * 0.25, y, s["navy"], 2.25)
                pad = 0.0
            self.text(sl, (xx + pad, y + hh * 0.07, cw - 2 * pad, hh * 0.2), it.get("label", ""), f["sub"], s["navy"], True,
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
        return hh

    def b_flow(self, sl, x, y, w, h, b):
        s, f = self.s, self.f
        steps = b.get("steps", [])[:LIMITS["flow"]]
        if not steps:
            return 0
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
                self.text(sl, (xx, y + 0.012, cw, th * 0.6), "%02d" % (i + 1), f["sub"], s["blue"], True)
                self.text(sl, (xx, y + 0.012 + th * 0.55, cw, th), title, f["body"], s["ink"], True)
                self.text(sl, (xx, y + 0.02 + th * 1.5, cw, hh - th * 1.5), desc, f["sub"], "3D4852")
            if i < n - 1:
                self.text(sl, (xx + cw, y, aw, th if self.style == "form" else hh * 0.3), "▶", f["note"] + 1,
                          s["navy"], align="c", anchor="m")
        return hh

    def b_note(self, sl, x, y, w, h, b):
        self.text(sl, (x, y, w, h), b.get("text", ""), self.f["note"], self.s["gray"], anchor="m")
        return h

    FIXED_H = {"head": 0.05, "note": 0.04}

    def blocks(self, sl, cols, ratio, top, bottom):
        """단마다 블록을 위에서 아래로 쌓는다. 남은 높이를 아직 그리지 않은 블록에 비(h)대로 나눠 주고,
        블록이 실제로 쓴 높이 바로 아래에서 다음 블록을 시작한다. 덜 쓴 높이는 뒤 블록(그림 등)이 받는다."""
        mx = self.s["mx"]
        gap = 0.022
        vgap = 0.014
        n = len(cols)
        ratio = (list(ratio or []) + [1] * n)[:n]
        tot = math.fsum(ratio)
        usable = 1 - 2 * mx - gap * (n - 1)
        x = mx
        for ci, col in enumerate(cols):
            w = usable * ratio[ci] / tot
            y = top
            for k, b in enumerate(col):
                t = b.get("type")
                rest = col[k:]
                if t in self.FIXED_H:
                    hh = self.FIXED_H[t]
                else:
                    fixed = math.fsum(self.FIXED_H.get(r.get("type"), 0) for r in rest if r.get("type") in self.FIXED_H)
                    room = (bottom - y) - fixed - vgap * (len(rest) - 1)
                    wsum = math.fsum(r.get("h", 1) for r in rest if r.get("type") not in self.FIXED_H) or 1.0
                    hh = max(room * b.get("h", 1) / wsum, 0.02)
                fn = getattr(self, "b_" + str(t), None)
                used = hh
                if fn is None:
                    self.warn.append("모르는 블록 종류 : %s" % t)
                else:
                    got = fn(sl, x, y, w, hh, b)
                    used = hh if got is None else got
                if used:
                    y += used + vgap
            x += w + gap

    # ---- 장 -----------------------------------------------------------------
    def num(self, i):
        return ROMAN[i - 1] if i <= len(ROMAN) else str(i)

    @staticmethod
    def chc(i):
        """i 장(1부터)의 장별 색(테마 강조색). 여섯째 장부터 되풀이."""
        return THEME_CH[(i - 1) % len(THEME_CH)]

    def cover(self):
        sp, s = self.spec, self.s
        sl = self.prs.slides.add_slide(self.L_cover)
        ct, st = sl.placeholders[0], sl.placeholders[1]
        ct.text = sp.get("title", "[과업명]")
        st.text = sp.get("kind", "[보고 종류]")
        if len(st.text) <= 6 and " " not in st.text:  # 짧은 이름은 띄어 쓰지 않고 글자 간격으로 넓힌다
            for r in st.text_frame.paragraphs[0].runs:
                r._r.get_or_add_rPr().set("spc", "2400")
        k = 1.0 if self.style == "form" else 1.1
        self.text(sl, (0.2, 0.535, 0.6, 0.05), sp.get("date", "[보고 일자]"), 18 * k, s["gray"], True, "c", "m")
        # 바닥 띠 : 왼쪽 발주처(로고 자리 + 이름), 오른쪽 수행사(이름 + 로고 자리)
        mx, lw = s["mx"], 0.1
        for x, label in ((mx, "[발주처 로고]"), (1 - mx - lw, "[수행사 로고]")):
            slot = self.box(sl, (x, 0.918, lw, 0.052), line=s["line"], lw=0.75, dash=True)
            self.put(slot, label, 9, s["gray"], False, "c", "m")
        self.text(sl, (mx + lw + 0.014, 0.918, 0.36, 0.052), sp.get("client", "[발주처]"), 13 * k, s["ink"], True, anchor="m")
        self.text(sl, (1 - mx - lw - 0.374, 0.918, 0.36, 0.052), sp.get("org", "[수행사]"), 13 * k, s["ink"], True, "r", "m")

    def toc(self, sl, pages, cur=None):
        """목차 목록 : 로마 숫자 · 장 이름 · 점선 · 쪽 번호(두 자리). cur 를 주면 그 장만 진하게(간지)."""
        s, f = self.s, self.f
        sl.shapes.title.text = "Contents"
        size = 24 if self.style == "form" else 26
        self.text(sl, (s["mx"], 0.208, 0.9, 0.045), self.spec.get("title", ""), size - 7, s["gray"], anchor="m")
        chs = self.spec.get("chapters", [])
        n = max(len(chs), 1)
        top = 0.31
        rh = min(0.56 / n, 0.105)
        xr, xn, xp = 0.25, 0.305, 0.78
        dim = "A3AAB4"
        for i, ch in enumerate(chs):
            y = top + i * rh
            on = cur is None or cur == i + 1
            name = ch.get("title", "")
            self.text(sl, (xr, y, 0.05, rh * 0.8), self.num(i + 1) + ".", size, self.chc(i + 1) if on else dim, True, anchor="m")
            self.text(sl, (xn, y, xp - xn, rh * 0.8), name, size, s["ink"] if on else dim, on, anchor="m")
            x_end = xn + self._em(name) * size * 12700 / self.W + 0.015
            if x_end < xp - 0.02:
                ln = self.line(sl, x_end, y + rh * 0.42, xp - 0.008, y + rh * 0.42, s["line"], 1.25)
                ln.line.dash_style = MSO_LINE.ROUND_DOT
            self.text(sl, (xp, y, 0.07, rh * 0.8), "%02d" % pages[i], size, s["navy"] if on else dim, True, "r", "m")

    def contents(self, pages):
        self.toc(self.prs.slides.add_slide(self.L_plain), pages)

    def divider(self, i, ch):
        """간지(디자인형) : 목차와 같은 모양에 이번 장만 진하게."""
        self.toc(self.prs.slides.add_slide(self.L_plain), self._pages, cur=i)

    def _tab(self, sl, rect, label):
        """「1.1」 소제목 탭 : 오른쪽이 비스듬한 장 색 탭(회사 양식 모양을 단색으로)."""
        x, y, w, h = self.r(*rect)
        cut = emu(h * 0.45)
        ff = sl.shapes.build_freeform(x, y, scale=1.0)
        ff.add_line_segments([(x + w, y), (x + w - cut, y + h), (x, y + h)], close=True)
        sh = ff.convert_to_shape()
        self._plain(sh)
        sh.fill.solid()
        paint(sh.fill.fore_color, self.cc)
        sh.line.fill.background()
        self.put(sh, label, self.f["tab"], "FFFFFF", True, "c", "m")
        sh.text_frame.margin_left = sh.text_frame.margin_right = 0
        sh.text_frame.margin_right = cut
        return sh

    def page(self, i, ch, sd, no, j=1):
        s, f = self.s, self.f
        mx = s["mx"]
        self.cc = self.chc(i)
        sl = self.prs.slides.add_slide(self.L_body)
        title = sd.get("title") or sd.get("t", "")
        sl.shapes.title.text = title
        # 머리 : 장 번호 블록(장 색) + 띠 안의 장 이름
        y0, y1 = s["band_y"]
        bw = s["blk_w"]
        self.box(sl, (0, y0, bw, y1 - y0), theme=self.cc)
        # 글 상자는 쪽 가장자리 5mm 안쪽에 둔다(띠 · 블록 바탕만 끝까지)
        self.text(sl, (0.025, y0 + 0.01, bw - 0.039, y1 - y0 - 0.02), self.num(i), f["num_blk"], "FFFFFF", True, "r", "m")
        self.text(sl, (bw + 0.0125, y0 + 0.01, s["logo"][0] - bw - 0.03, y1 - y0 - 0.02), ch.get("title", ""), f["ch"],
                  s["ink"], True, anchor="m")
        # 소제목 탭 「i.j」 + 제목(제목 자리) + 가는 선
        tw = s["tab_w"]
        self._tab(sl, (mx, s["tab_y"], tw, s["tab_h"]), "%d.%d" % (i, j))
        self.line(sl, mx + tw, s["tab_y"] + s["tab_h"], 1 - mx, s["tab_y"] + s["tab_h"], s["line"], 0.75)
        top = s["body_y"]
        if sd.get("lead"):
            lh = top - s["lead_y"] - 0.012
            self.text(sl, (mx, s["lead_y"], 1 - 2 * mx, lh), "▸ " + sd["lead"], f["lead"], s["navy"], self.style == "form",
                      anchor="m")
        else:
            top = s["lead_y"] + 0.01
        bottom = s["body_b"]
        if sd.get("take"):
            bottom = s["take_y"] - 0.018
            if self.style == "form":
                tk = self.box(sl, (mx, s["take_y"], 1 - 2 * mx, s["take_h"]), fill=s["navy"])
                self.put(tk, re.sub(r"\{\{|\}\}|\[\[|\]\]", "", sd["take"]), f["take"], "FFFFFF", True, "c", "m")
            else:
                self.line(sl, mx, s["take_y"], 1 - mx, s["take_y"], s["navy"], 1.5)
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
        chars = len(title) + visible_chars(sd.get("lead", "")) + visible_chars(sd.get("take", ""))
        for col in sd.get("cols", []):
            for b in col:
                chars += visible_chars(b)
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

    def chapters(self):
        """이 스타일에서 만들 장(章)과 장표. 장표의 "only" 가 다른 스타일이면 뺀다. 장표가 하나도 없는 장은 뺀다."""
        out = []
        for ch in self.spec.get("chapters", []):
            sds = [sd for sd in ch.get("slides", []) if sd.get("only", self.style) == self.style]
            if sds:
                out.append(dict(ch, slides=sds))
        return out

    def has_divider(self, ch):
        """간지는 간지를 쓰는 스타일(디자인형)에서, 본문이 2장 이상인 장에만 넣는다."""
        return bool(load_types()["styles"][self.style]["divider"]) and len(ch["slides"]) >= 2

    def build(self):
        chs = self.chapters()
        self.spec = dict(self.spec, chapters=chs)
        pages, no = [], 3
        for ch in chs:
            pages.append(no)
            no += len(ch["slides"]) + (1 if self.has_divider(ch) else 0)
        self._pages = pages
        self.cover()
        self.contents(pages)
        no = 2
        for i, ch in enumerate(chs, 1):
            if self.has_divider(ch):
                no += 1
                self.divider(i, ch)
            for j, sd in enumerate(ch["slides"], 1):
                no += 1
                self.page(i, ch, sd, no, j)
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
                                                           ["[분야]", "[의견 원문 요지]", "[조치 내용]", "일부반영"],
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
