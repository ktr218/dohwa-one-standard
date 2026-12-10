# -*- coding: utf-8 -*-
"""보고자료 · 표지 한글(HWPX) 틀을 만든다. Python 표준 라이브러리만 쓴다.

    python make_forms.py                           forms.json 과 covers.json 의 틀을 모두 만든다
    python make_forms.py --covers                  assets/covers.json 의 표지 틀만 assets/covers/ 에 만든다
    python make_forms.py --out <폴더>               다른 폴더에 만든다(시험 · 견주기용)
    python make_forms.py --form brief_b --head skybox --out <폴더>  틀 하나를 지정한 제목 모양으로 만든다
    python make_forms.py --list                    틀 목록만 보인다 (--covers 와 함께 쓰면 표지 목록)
    python make_forms.py --list-heads              맨 위 제목 모양 8가지 목록을 보인다

같은 JSON 이면 같은 바이트의 파일이 나온다(zip 시각 · 순서 고정).
쪽 모양 · 글꼴 · 표 선은 회사 보고자료 · 표지 양식을 따른다(references/report-forms.md · references/covers.md).
글꼴 : HY헤드라인M · 휴먼명조 · 한양중고딕 · 맑은 고딕 (표지만 HY울릉도M 추가 허용).
"""
import argparse
import json
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
SPEC = HERE.parent / "assets" / "forms.json"
OUT = HERE.parent / "assets" / "forms"
COVER_SPEC = HERE.parent / "assets" / "covers.json"
COVERS_OUT = HERE.parent / "assets" / "covers"
DELIV_SPEC = HERE.parent / "assets" / "deliverables.json"
DELIV_OUT = HERE.parent / "assets" / "deliverables"
FIXED_TIME = (2026, 1, 1, 0, 0, 0)
AUTHOR = "DOHWA ONE Standard"
MM = 283.465  # 1mm = 283.465 HWPUNIT
A4_W, A4_H = 59528, 84188
A3_W, A3_H = 84188, 119055
FONTS = ["HY헤드라인M", "휴먼명조", "한양중고딕", "맑은 고딕"]
COVER_FONTS = FONTS + ["HY울릉도M"]
HY, MJ, JG, MG, UL = range(5)
FONT_KEY = {"HY": HY, "MJ": MJ, "JG": JG, "MG": MG, "UL": UL}
ROMAN = "ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ"
BAR_COLOR = "#000066"   # 큰 제목 막대 번호 칸
BAR_BLUE = "#315F97"    # 파랑 띠형 막대 번호 칸
BAR_BLUE_BG = "#EBF1F8" # 파랑 띠형 막대 제목 칸 바탕
BAR_LINE = "#A6A6A6"    # 큰 제목 막대 제목 칸 밑줄
HEAD_FILL = "#D6D6D6"   # 표 머리 줄
BOX_FILL = "#F2F2F2"    # 요약 상자
SHADOW = "#204C00"      # 조치결과서 표지 상자 그림자
SKY_FILL = "#E8F1FA"    # 하늘 띠 상자 바탕
SKY_LINE = "#2E75B6"    # 하늘 띠 상자 선
NAVY_DARK = "#1F3864"   # 그림자 · 색 줄 · 짧은 막대 남색
TRI_ORANGE = "#ED7D31"  # 색 줄 주황
TRI_GREEN = "#70AD47"   # 색 줄 초록

HEAD_STYLES = [
    ("line", "위아래 굵은 선"),
    ("blackbar", "검정 굵은 띠"),
    ("skybox", "하늘 띠 상자"),
    ("underline", "밑줄 제목"),
    ("shadow", "그림자 상자"),
    ("tricolor", "색 줄"),
    ("navytop", "짧은 막대 + 이중 선"),
    ("label", "라벨 + 상자"),
]
HEAD_KEYS = [k for k, _ in HEAD_STYLES]

NS = ('xmlns:ha="http://www.hancom.co.kr/hwpml/2011/app" '
      'xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph" '
      'xmlns:hp10="http://www.hancom.co.kr/hwpml/2016/paragraph" '
      'xmlns:hs="http://www.hancom.co.kr/hwpml/2011/section" '
      'xmlns:hc="http://www.hancom.co.kr/hwpml/2011/core" '
      'xmlns:hh="http://www.hancom.co.kr/hwpml/2011/head" '
      'xmlns:hhs="http://www.hancom.co.kr/hwpml/2011/history" '
      'xmlns:hm="http://www.hancom.co.kr/hwpml/2011/master-page" '
      'xmlns:hpf="http://www.hancom.co.kr/schema/2011/hpf" '
      'xmlns:dc="http://purl.org/dc/elements/1.1/" '
      'xmlns:opf="http://www.idpf.org/2007/opf/" '
      'xmlns:ooxmlchart="http://www.hancom.co.kr/hwpml/2016/ooxmlchart" '
      'xmlns:epub="http://www.idpf.org/2007/ops" '
      'xmlns:config="urn:oasis:names:tc:opendocument:xmlns:config:1.0"')
XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>'

# 글자 모양 : 이름 → (글꼴, 크기 pt, 굵게, 색)
CHAR = {
    "body": (MJ, 14, False, "#000000"),
    "blank": (MJ, 13, False, "#000000"),
    "tiny": (MJ, 1, False, "#000000"),
    "title_sub": (HY, 13, False, "#000000"),
    "title": (HY, 22, False, "#000000"),
    "bar_no": (HY, 15, False, "#FFFFFF"),
    "bar": (HY, 15, False, "#000000"),
    "h1": (HY, 15, False, "#000000"),
    "note": (JG, 11, False, "#000000"),
    "th": (MJ, 12, True, "#000000"),
    "td": (MJ, 12, False, "#000000"),
    "cv_sub": (HY, 20, True, "#000000"),
    "cv_title": (HY, 40, True, "#000000"),
    "cv_date": (HY, 20, True, "#000000"),
    "cv_org": (HY, 20, True, "#000000"),
    "a_sub": (HY, 18, True, "#000000"),
    "a_title": (HY, 24, True, "#000000"),
    "a_date": (MG, 24, True, "#000000"),
    "a_client": (MG, 28, True, "#000000"),
    "a_h1": (MG, 15, True, "#000000"),
    "a_th": (MJ, 13, True, "#000000"),
    "m_title": (MJ, 24, True, "#000000"),
    "m_item": (MJ, 13, True, "#000000"),
    "m_th": (MJ, 13, True, "#000000"),
}
CHAR_ID = {k: i for i, k in enumerate(CHAR)}

# 새 형(B · C · VE) · 제목 모양에서만 필요할 때 header.xml 뒤에 덧붙이는 글자 모양 (기존 A형 바이트 유지)
EXTRA_CHAR = {
    "mg_th": (MG, 12, True, "#000000"),
    "mg_td": (MG, 12, False, "#000000"),
    "ve_form": (MJ, 11, False, "#000000"),
    "ve_title": (HY, 18, True, "#000000"),
    "head_title_lg": (HY, 24, False, "#000000"),
    "head_title_wide": (HY, 22, False, "#000000", 20),
    "head_label_tag": (HY, 14, False, "#FFFFFF"),
    "head_caption": (JG, 10, False, "#000000"),
}

# 문단 모양 : 이름 → (정렬, 왼쪽 여백, 내어쓰기, 위 간격, 아래 간격, 줄 간격 %)  (길이 HWPUNIT, 1pt = 100)
PARA = {
    "body": ("JUSTIFY", 0, 0, 0, 0, 160),
    "center": ("CENTER", 0, 0, 0, 0, 160),
    "blank": ("JUSTIFY", 0, 0, 0, 0, 200),
    "gap_s": ("CENTER", 0, 0, 5000, 0, 100),
    "gap_m": ("CENTER", 0, 0, 10000, 0, 100),
    "gap_l": ("CENTER", 0, 0, 16000, 0, 100),
    "h1": ("JUSTIFY", 0, 2000, 600, 0, 160),
    "h2": ("JUSTIFY", 1000, 2028, 200, 0, 160),
    "h3": ("JUSTIFY", 3000, 1300, 0, 0, 160),
    "note": ("JUSTIFY", 3000, 1500, 0, 0, 130),
    "fnote": ("JUSTIFY", 0, 0, 100, 0, 130),
    "unit": ("RIGHT", 0, 0, 300, 0, 130),
    "attach": ("JUSTIFY", 0, 0, 600, 0, 160),
    "tblp": ("LEFT", 0, 0, 100, 0, 100),
    "barp": ("LEFT", 0, 0, 1000, 300, 100),
    "tc": ("CENTER", 0, 0, 0, 0, 130),
    "tl": ("JUSTIFY", 0, 0, 0, 0, 130),
    "t2": ("JUSTIFY", 0, 1700, 0, 0, 130),
    "t3": ("JUSTIFY", 1200, 1100, 0, 0, 130),
    "boxp": ("JUSTIFY", 0, 0, 0, 0, 150),
    "m_item": ("JUSTIFY", 0, 0, 0, 0, 160),
    "a_h1": ("JUSTIFY", 0, 0, 0, 200, 130),
}
PARA_ID = {k: i for i, k in enumerate(PARA)}

# 제목 모양에서만 필요할 때 header.xml 뒤에 덧붙이는 문단 모양 (기존 A형 바이트 유지)
EXTRA_PARA = {
    "head_right": ("RIGHT", 0, 0, 80, 0, 130),
    "head_left": ("LEFT", 0, 0, 0, 80, 130),
    "head_center": ("CENTER", 0, 0, 0, 60, 130),
    "head_cap": ("LEFT", 0, 0, 0, 570, 120),
    "head_gap": ("LEFT", 0, 0, 300, 400, 160),
}
CELL_H = 1900


# ---- 머리(header.xml) -----------------------------------------------------
class Fills:
    """테두리 · 바탕 모음. 같은 꼴은 한 번만 만든다. side = (종류, 굵기 mm, 색) 또는 None."""

    def __init__(self):
        self.items = []
        self.get(None, None, None, None)  # 1 : 선 없음(쪽 테두리 · 글자)

    def get(self, l, r, t, b, fill=None):
        key = (l, r, t, b, fill)
        if key not in self.items:
            self.items.append(key)
        return self.items.index(key) + 1

    def xml(self):
        out = []
        for i, (l, r, t, b, fill) in enumerate(self.items, 1):
            sides = ""
            for name, s in (("leftBorder", l), ("rightBorder", r), ("topBorder", t), ("bottomBorder", b)):
                typ, w, c = s if s else ("NONE", 0.12, "#000000")
                sides += '<hh:%s type="%s" width="%s mm" color="%s"/>' % (name, typ, w, c)
            brush = ('<hc:fillBrush><hc:winBrush faceColor="%s" hatchColor="#000000" alpha="0"/></hc:fillBrush>' % fill
                     if fill else "")
            out.append('<hh:borderFill id="%d" threeD="0" shadow="0" centerLine="NONE" breakCellSeparateLine="0">'
                       '<hh:slash type="NONE" Crooked="0" isCounter="0"/><hh:backSlash type="NONE" Crooked="0" isCounter="0"/>'
                       '%s<hh:diagonal type="SOLID" width="0.1 mm" color="#000000"/>%s</hh:borderFill>' % (i, sides, brush))
        return '<hh:borderFills itemCnt="%d">%s</hh:borderFills>' % (len(self.items), "".join(out))


def char_pr(i, font, size, bold, color, spacing=0, underline=False):
    langs = ("hangul", "latin", "hanja", "japanese", "other", "symbol", "user")

    def all7(v):
        return " ".join('%s="%s"' % (k, v) for k in langs)

    u_type = "BOTTOM" if underline else "NONE"
    return ('<hh:charPr id="%d" height="%d" textColor="%s" shadeColor="none" useFontSpace="0" useKerning="0" '
            'symMark="NONE" borderFillIDRef="1"><hh:fontRef %s/><hh:ratio %s/><hh:spacing %s/><hh:relSz %s/>'
            '<hh:offset %s/>%s<hh:underline type="%s" shape="SOLID" color="#000000"/>'
            '<hh:strikeout shape="NONE" color="#000000"/><hh:outline type="NONE"/>'
            '<hh:shadow type="NONE" color="#B2B2B2" offsetX="10" offsetY="10"/></hh:charPr>'
            % (i, round(size * 100), color, all7(font), all7(100), all7(spacing), all7(100), all7(0),
               "<hh:bold/>" if bold else "", u_type))


def para_pr(i, align, left, hang, prev, nxt, ls, tab_id=0):
    """한글이 저장하는 꼴 : case 는 HWPUNIT 그대로, default 는 그 두 배."""

    def margin(k):
        return ('<hh:margin><hc:intent value="%d" unit="HWPUNIT"/><hc:left value="%d" unit="HWPUNIT"/>'
                '<hc:right value="0" unit="HWPUNIT"/><hc:prev value="%d" unit="HWPUNIT"/>'
                '<hc:next value="%d" unit="HWPUNIT"/></hh:margin>'
                '<hh:lineSpacing type="PERCENT" value="%d" unit="HWPUNIT"/>' % (-hang * k, left * k, prev * k, nxt * k, ls))

    return ('<hh:paraPr id="%d" tabPrIDRef="%d" condense="0" fontLineHeight="0" snapToGrid="0" '
            'suppressLineNumbers="0" checked="0"><hh:align horizontal="%s" vertical="BASELINE"/>'
            '<hh:heading type="NONE" idRef="0" level="0"/>'
            '<hh:breakSetting breakLatinWord="KEEP_WORD" breakNonLatinWord="KEEP_WORD" widowOrphan="0" '
            'keepWithNext="0" keepLines="0" pageBreakBefore="0" lineWrap="BREAK"/>'
            '<hh:autoSpacing eAsianEng="0" eAsianNum="0"/>'
            '<hp:switch><hp:case hp:required-namespace="http://www.hancom.co.kr/hwpml/2016/HwpUnitChar">%s</hp:case>'
            '<hp:default>%s</hp:default></hp:switch>'
            '<hh:border borderFillIDRef="1" offsetLeft="0" offsetRight="0" offsetTop="0" offsetBottom="0" '
            'connect="0" ignoreMargin="0"/></hh:paraPr>' % (i, tab_id, align, margin(1), margin(2)))


def header_xml(fills, extra_chars=(), extra_paras=(), extra_tabs=()):
    resolved_chars = [EXTRA_CHAR[k] if isinstance(k, str) else k for k in extra_chars]
    resolved_paras = [EXTRA_PARA[k] if isinstance(k, str) else k for k in extra_paras]
    font_list = COVER_FONTS if any(spec[0] >= len(FONTS) for spec in resolved_chars) else FONTS
    faces = "".join('<hh:fontface lang="%s" fontCnt="%d">%s</hh:fontface>'
                    % (lang, len(font_list), "".join('<hh:font id="%d" face="%s" type="TTF" isEmbedded="0"/>' % (i, f)
                                                     for i, f in enumerate(font_list)))
                    for lang in ("HANGUL", "LATIN", "HANJA", "JAPANESE", "OTHER", "SYMBOL", "USER"))
    chars = "".join(char_pr(CHAR_ID[k], *v) for k, v in CHAR.items())
    chars += "".join(char_pr(len(CHAR) + i, *spec) for i, spec in enumerate(resolved_chars))
    tabs = '<hh:tabPr id="0" autoTabLeft="0" autoTabRight="0"/>'
    for i, pos in enumerate(extra_tabs, 1):
        tabs += ('<hh:tabPr id="%d" autoTabLeft="0" autoTabRight="0"><hp:switch>'
                 '<hp:case hp:required-namespace="http://www.hancom.co.kr/hwpml/2016/HwpUnitChar">'
                 '<hh:tabItem pos="%d" type="RIGHT" leader="DOT" unit="HWPUNIT"/></hp:case>'
                 '<hp:default><hh:tabItem pos="%d" type="RIGHT" leader="DOT"/></hp:default>'
                 '</hp:switch></hh:tabPr>' % (i, pos, pos * 2))
    paras = "".join(para_pr(PARA_ID[k], *v) for k, v in PARA.items())
    paras += "".join(para_pr(len(PARA) + i, *spec) for i, spec in enumerate(resolved_paras))
    return (XML + '<hh:head %s version="1.4" secCnt="1">'
            '<hh:beginNum page="1" footnote="1" endnote="1" pic="1" tbl="1" equation="1"/><hh:refList>'
            '<hh:fontfaces itemCnt="7">%s</hh:fontfaces>%s'
            '<hh:charProperties itemCnt="%d">%s</hh:charProperties>'
            '<hh:tabProperties itemCnt="%d">%s</hh:tabProperties>'
            '<hh:paraProperties itemCnt="%d">%s</hh:paraProperties>'
            '<hh:styles itemCnt="1"><hh:style id="0" type="PARA" name="바탕글" engName="Normal" paraPrIDRef="0" '
            'charPrIDRef="0" nextStyleIDRef="0" langID="1042" lockForm="0"/></hh:styles>'
            '</hh:refList><hh:compatibleDocument targetProgram="HWP201X"><hh:layoutCompatibility/>'
            '</hh:compatibleDocument><hh:docOption><hh:linkinfo path="" pageInherit="0" footnoteInherit="0"/>'
            '</hh:docOption><hh:trackchageConfig flags="0"/></hh:head>'
            % (NS, faces, fills.xml(), len(CHAR) + len(resolved_chars), chars,
               1 + len(extra_tabs), tabs, len(PARA) + len(resolved_paras), paras))


# ---- 본문(section0.xml) ---------------------------------------------------
def paper_size(form):
    """쪽 크기(세로 기준 폭, 높이 HWPUNIT). A4 · A3 또는 사용자 크기 [폭mm, 높이mm]."""
    p = form.get("paper", "A4")
    if isinstance(p, (list, tuple)) and len(p) == 2:
        w, h = round(MM * p[0]), round(MM * p[1])
        return (w, h) if w <= h else (h, w)
    if p == "A3":
        return A3_W, A3_H
    if p == "A4":
        return A4_W, A4_H
    raise ValueError("알 수 없는 종이 크기 : %r" % (p,))


def page_of(form):
    m = form["margin"]  # mm : 왼 · 오른 · 위 · 아래 · 머리말 · 꼬리말
    land = form.get("landscape", False)
    pw, ph = paper_size(form)
    text_w = (ph if land else pw) - round(MM * m[0]) - round(MM * m[1])
    return land, [round(MM * v) for v in m], text_w


def sec_pr(form):
    land, m, _ = page_of(form)
    pw, ph = paper_size(form)
    return ('<hp:secPr id="" textDirection="HORIZONTAL" spaceColumns="1134" tabStop="8000" outlineShapeIDRef="0" '
            'memoShapeIDRef="0" textVerticalWidthHead="0" masterPageCnt="0">'
            '<hp:grid lineGrid="0" charGrid="0" wonggojiFormat="0"/>'
            '<hp:startNum pageStartsOn="BOTH" page="0" pic="0" tbl="0" equation="0"/>'
            '<hp:visibility hideFirstHeader="0" hideFirstFooter="0" hideFirstMasterPage="0" border="SHOW_ALL" '
            'fill="SHOW_ALL" hideFirstPageNum="0" hideFirstEmptyLine="0" showLineNumber="0"/>'
            '<hp:lineNumberShape restartType="0" countBy="0" distance="0" startNumber="0"/>'
            '<hp:pagePr landscape="%s" width="%d" height="%d" gutterType="LEFT_ONLY">'
            '<hp:margin header="%d" footer="%d" gutter="0" left="%d" right="%d" top="%d" bottom="%d"/></hp:pagePr>'
            '<hp:footNotePr><hp:autoNumFormat type="DIGIT" userChar="" prefixChar="" suffixChar=")" supscript="0"/>'
            '<hp:noteLine length="-1" type="SOLID" width="0.12 mm" color="#000000"/>'
            '<hp:noteSpacing betweenNotes="283" belowLine="567" aboveLine="850"/>'
            '<hp:numbering type="CONTINUOUS" newNum="1"/><hp:placement place="EACH_COLUMN" beneathText="0"/>'
            '</hp:footNotePr><hp:endNotePr><hp:autoNumFormat type="DIGIT" userChar="" prefixChar="" suffixChar=")" '
            'supscript="0"/><hp:noteLine length="14692344" type="SOLID" width="0.12 mm" color="#000000"/>'
            '<hp:noteSpacing betweenNotes="0" belowLine="567" aboveLine="850"/>'
            '<hp:numbering type="CONTINUOUS" newNum="1"/><hp:placement place="END_OF_DOCUMENT" beneathText="0"/>'
            '</hp:endNotePr>'
            '<hp:pageBorderFill type="BOTH" borderFillIDRef="1" textBorder="PAPER" headerInside="0" footerInside="0" '
            'fillArea="PAPER"><hp:offset left="1417" right="1417" top="1417" bottom="1417"/></hp:pageBorderFill>'
            '</hp:secPr><hp:ctrl><hp:colPr id="" type="NEWSPAPER" layout="LEFT" colCount="1" sameSz="1" '
            'sameGap="0"/></hp:ctrl>'
            % ("NARROWLY" if land else "WIDELY", pw, ph, m[4], m[5], m[0], m[1], m[2], m[3]))


S = lambda w, c="#000000": ("SOLID", w, c)  # noqa: E731
DBL = ("DOUBLE_SLIM", 0.5, "#000000")
THIN = S(0.12)


def cell_kind(text):
    """칸 안 줄 맨 앞 기호 → 문단 모양"""
    if text.startswith(("○", "◦", "❍", "▣", "▷")):
        return "t2"
    if text.startswith("- "):
        return "t3"
    return None


class Doc:
    def __init__(self, form):
        self.form = form
        self.fills = Fills()
        self.parts = []
        self.pid = 0
        self.tid = 0
        self.bar_no = 0
        self.lead = sec_pr(form)
        pn = form.get("page_number", True)
        if pn:
            fmt = "ROMAN_SMALL" if pn == "roman" else "DIGIT"
            self.lead += '<hp:ctrl><hp:pageNum pos="BOTTOM_CENTER" formatType="%s" sideChar="-"/></hp:ctrl>' % fmt
        if form.get("cover"):
            self.lead += ('<hp:ctrl><hp:pageHiding hideHeader="0" hideFooter="0" hideMasterPage="0" hideBorder="0" '
                          'hideFill="0" hidePageNum="1"/></hp:ctrl>')
        self.text_w = page_of(form)[2]
        self.next_break = False
        self.next_ctrl = ""
        self.extra_chars = []
        self.extra_paras = []
        self.extra_tabs = []
        self.sid = 0

    def tab_id(self, pos):
        if pos not in self.extra_tabs:
            self.extra_tabs.append(pos)
        return 1 + self.extra_tabs.index(pos)

    def toc_line(self, spec):
        """점선 이끌기 + 오른쪽 끝 장-쪽 번호가 있는 목차 줄."""
        tid = self.tab_id(self.text_w)
        left_hu = round(MM * spec.get("left_mm", 0))
        prev_hu = round(spec.get("prev_pt", 0) * 100)
        nxt_hu = round(spec.get("next_pt", 0) * 100)
        ls = spec.get("ls", 160)
        f_idx = FONT_KEY[spec.get("font", "MG")]
        sz = spec.get("size", 11)
        bd = spec.get("bold", False)
        pspec = ("LEFT", left_hu, 0, prev_hu, nxt_hu, ls, tid)
        cspec = (f_idx, sz, bd, "#000000")
        self.pid += 1
        ctrl = ""
        if self.lead:
            ctrl, self.lead = self.lead, ""
        if self.next_ctrl:
            ctrl, self.next_ctrl = ctrl + self.next_ctrl, ""
        cid = self.cid(cspec)
        head = '<hp:run charPrIDRef="%d">%s</hp:run>' % (cid, ctrl) if ctrl else ""
        right = spec.get("right", "")
        if right:
            body = ('<hp:run charPrIDRef="%d"><hp:t>%s</hp:t>'
                    '<hp:tab width="2000" leader="2" type="2"/>'
                    '<hp:t>%s</hp:t></hp:run>' % (cid, escape(spec["left"]), escape(right)))
        else:
            body = '<hp:run charPrIDRef="%d"><hp:t>%s</hp:t></hp:run>' % (cid, escape(spec["left"]))
        brk = "1" if self.next_break else "0"
        self.next_break = False
        self.parts.append(
            '<hp:p id="%d" paraPrIDRef="%d" styleIDRef="0" pageBreak="%s" columnBreak="0" merged="0">%s%s</hp:p>'
            % (self.pid, self.pid_of(pspec), brk, head, body)
        )

    def cid(self, name):
        if isinstance(name, tuple):
            if name not in self.extra_chars:
                self.extra_chars.append(name)
            return len(CHAR) + self.extra_chars.index(name)
        if name in CHAR_ID:
            return CHAR_ID[name]
        if name in EXTRA_CHAR:
            if name not in self.extra_chars:
                self.extra_chars.append(name)
            return len(CHAR) + self.extra_chars.index(name)
        raise KeyError(name)

    def pid_of(self, name):
        if isinstance(name, tuple):
            if name not in self.extra_paras:
                self.extra_paras.append(name)
            return len(PARA) + self.extra_paras.index(name)
        if name in PARA_ID:
            return PARA_ID[name]
        if name in EXTRA_PARA:
            if name not in self.extra_paras:
                self.extra_paras.append(name)
            return len(PARA) + self.extra_paras.index(name)
        raise KeyError(name)

    # 문단
    def p(self, para, runs, extra=""):
        """runs = [(글자 모양, 글)]. 첫 문단에는 구역 설정을 넣는다."""
        self.pid += 1
        ctrl = ""
        if self.lead:
            ctrl, self.lead = self.lead, ""
        if self.next_ctrl:
            ctrl, self.next_ctrl = ctrl + self.next_ctrl, ""
        first = self.cid(runs[0][0]) if runs else CHAR_ID["body"]
        head = '<hp:run charPrIDRef="%d">%s</hp:run>' % (first, ctrl) if ctrl else ""
        body = "".join('<hp:run charPrIDRef="%d"><hp:t>%s</hp:t></hp:run>' % (self.cid(c), escape(t)) for c, t in runs)
        if extra:
            body += '<hp:run charPrIDRef="%d">%s<hp:t/></hp:run>' % (first, extra)
        brk = "1" if self.next_break else "0"
        self.next_break = False
        return ('<hp:p id="%d" paraPrIDRef="%d" styleIDRef="0" pageBreak="%s" columnBreak="0" merged="0">%s%s</hp:p>'
                % (self.pid, self.pid_of(para), brk, head, body))

    def add(self, para, char, text):
        self.parts.append(self.p(para, [(char, text)]))

    def cell_p(self, para, char, text):
        self.pid += 1
        return ('<hp:p id="%d" paraPrIDRef="%d" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0">'
                '<hp:run charPrIDRef="%d"><hp:t>%s</hp:t></hp:run></hp:p>'
                % (self.pid, self.pid_of(para), self.cid(char), escape(text)))

    # 표
    def tbl(self, cells, n_rows, n_cols, col_w, row_h, para="tblp", repeat=0):
        """cells = [(행, 열, 행 수, 열 수, 문단 XML, 테두리 id)]"""
        self.tid += 1
        rows = []
        for r in range(n_rows):
            tcs = []
            for (r0, c0, rs, cs, inner, bf) in cells:
                if r0 != r:
                    continue
                w = sum(col_w[c0:c0 + cs])
                h = sum(row_h[r0:r0 + rs])
                tcs.append('<hp:tc name="" header="%d" hasMargin="0" protect="0" editable="0" dirty="0" '
                           'borderFillIDRef="%d"><hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" '
                           'vertAlign="CENTER" linkListIDRef="0" linkListNextIDRef="0" textWidth="0" textHeight="0" '
                           'hasTextRef="0" hasNumRef="0">%s</hp:subList><hp:cellAddr colAddr="%d" rowAddr="%d"/>'
                           '<hp:cellSpan colSpan="%d" rowSpan="%d"/><hp:cellSz width="%d" height="%d"/>'
                           '<hp:cellMargin left="510" right="510" top="141" bottom="141"/></hp:tc>'
                           % (1 if r < repeat else 0, bf, inner, c0, r0, cs, rs, w, h))
            rows.append("<hp:tr>%s</hp:tr>" % "".join(tcs))
        x = ('<hp:tbl id="%d" zOrder="%d" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" '
             'lock="0" dropcapstyle="None" pageBreak="CELL" repeatHeader="%d" rowCnt="%d" colCnt="%d" '
             'cellSpacing="0" borderFillIDRef="1" noAdjust="0">'
             '<hp:sz width="%d" widthRelTo="ABSOLUTE" height="%d" heightRelTo="ABSOLUTE" protect="0"/>'
             '<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" '
             'vertRelTo="PARA" horzRelTo="COLUMN" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
             '<hp:outMargin left="0" right="0" top="0" bottom="0"/>'
             '<hp:inMargin left="510" right="510" top="141" bottom="141"/>%s</hp:tbl>'
             % (1000 + self.tid, self.tid, 1 if repeat else 0, n_rows, n_cols, sum(col_w), sum(row_h), "".join(rows)))
        self.parts.append(self.p(para, [], extra=x))

    def widths(self, ratio, total=None):
        total = total or self.text_w
        ws = [int(total * w / sum(ratio)) for w in ratio]
        ws[-1] = total - sum(ws[:-1])
        return ws

    def grid(self, t):
        """표 자료(json) → 칸 목록. 칸 = 글 또는 {"t": 글 또는 글 목록, "cs": 열 수, "rs": 행 수, "a": "l"|"c"}"""
        style = t.get("style", "open")
        head = t.get("head", 1)
        label = t.get("label", False)
        rows = t["rows"]
        n_cols = len(t["widths"])
        n_rows = len(rows)
        taken = [[False] * n_cols for _ in range(n_rows)]
        aligns = t.get("align") or []
        out = []
        head_fill = t.get("head_fill", HEAD_FILL)
        for r, row in enumerate(rows):
            c = 0
            for cell in row:
                while c < n_cols and taken[r][c]:
                    c += 1
                cell = cell if isinstance(cell, dict) else {"t": cell}
                cs, rs = cell.get("cs", 1), cell.get("rs", 1)
                for rr in range(r, r + rs):
                    for cc in range(c, c + cs):
                        taken[rr][cc] = True
                is_head = r < head or (label and c == 0)
                al = cell.get("a") or ("c" if is_head else (aligns[c] if c < len(aligns) else "c"))
                texts = cell["t"] if isinstance(cell["t"], list) else [cell["t"]]
                ch = cell.get("char") or (t.get("th", "th") if is_head else t.get("td", "td"))
                inner = "".join(
                    self.cell_p(((cell_kind(x) if al != "c" else None) or ("tc" if al == "c" else "tl"))
                                if not is_head else "tc", ch, x)
                    for x in texts)
                bf = self.border(style, r, c, rs, cs, n_rows, n_cols, head, is_head, head_fill)
                out.append((r, c, rs, cs, inner, bf))
                c += cs
        row_h = [t.get("row_h", {}).get(str(i), CELL_H) for i in range(n_rows)]
        return out, n_rows, n_cols, row_h

    def border(self, style, r, c, rs, cs, n_rows, n_cols, head, is_head, head_fill=HEAD_FILL):
        r1, c1 = r + rs, c + cs
        fill = head_fill if is_head and style != "minutes" else None
        if style == "open":  # 맨 왼쪽 · 오른쪽 세로선 없는 열린 표
            left = None if c == 0 else THIN
            right = None if c1 == n_cols else THIN
            top = S(0.4) if r == 0 else (DBL if head and r == head else THIN)
            bottom = S(0.4) if r1 == n_rows else (DBL if head and r1 == head else THIN)
        elif style == "closed":  # 조치결과서 : 바깥 0.5, 머리 아래 이중선
            left = S(0.5) if c == 0 else THIN
            right = S(0.5) if c1 == n_cols else THIN
            top = S(0.5) if r == 0 else (DBL if r == head else THIN)
            bottom = S(0.5) if r1 == n_rows else (DBL if r1 == head else THIN)
        else:  # minutes : 바깥 0.4, 안쪽 0.12, 바탕 없음
            left = S(0.4) if c == 0 else THIN
            right = S(0.4) if c1 == n_cols else THIN
            top = S(0.4) if r == 0 else THIN
            bottom = S(0.4) if r1 == n_rows else THIN
        return self.fills.get(left, right, top, bottom, fill)

    def table(self, t):
        cells, n_rows, n_cols, row_h = self.grid(t)
        self.tbl(cells, n_rows, n_cols, self.widths(t["widths"]), row_h, repeat=t.get("head", 1))

    # 덩어리
    def title_box(self, sub, title):
        """1행×1열, 위 · 아래만 굵은 선 1.5mm"""
        bf = self.fills.get(None, None, S(1.5), S(1.5))
        inner = (self.cell_p("center", "title_sub", sub) if sub else "") + self.cell_p("center", "title", title)
        self.tbl([(0, 0, 1, 1, inner, bf)], 1, 1, [self.text_w], [4800 if sub else 3400])

    def head_box(self, style, sub, title, date=None):
        """맨 위 제목(헤드라인) 모양 8가지."""
        if style == "line":
            self.title_box(sub, title)
        elif style == "blackbar":
            bar = self.fills.get(None, None, None, None, "#000000")
            none = self.fills.get(None, None, None, None)
            sub_lines = sub if isinstance(sub, list) else (sub.split("\n") if sub else [])
            inner = "".join(self.cell_p("tc", "title_sub", s) for s in sub_lines[:2])
            inner += self.cell_p("tc", "head_title_lg", title)
            cells = [(0, 0, 1, 1, self.cell_p("tc", "tiny", ""), bar),
                     (1, 0, 1, 1, inner, none),
                     (2, 0, 1, 1, self.cell_p("tc", "tiny", ""), bar)]
            self.tbl(cells, 3, 1, [self.text_w], [850, 5200 if sub else 3600, 850])
        elif style == "skybox":
            if sub:
                self.add("head_center", "title_sub", sub)
            bf = self.fills.get(None, None, S(1.5, SKY_LINE), S(1.5, SKY_LINE), SKY_FILL)
            self.tbl([(0, 0, 1, 1, self.cell_p("tc", "title", title), bf)], 1, 1, [self.text_w], [3400])
        elif style == "underline":
            none = self.fills.get(None, None, None, None)
            line_bf = self.fills.get(None, None, S(1.5, "#000000"), S(0.4, "#000000"))
            col_w = self.widths([20, 60, 20])
            cells = [(0, 0, 1, 3, self.cell_p("tc", "head_title_wide", title), none),
                     (1, 0, 1, 1, self.cell_p("tc", "tiny", ""), none),
                     (1, 1, 1, 1, self.cell_p("tc", "tiny", ""), line_bf),
                     (1, 2, 1, 1, self.cell_p("tc", "tiny", ""), none)]
            self.tbl(cells, 2, 3, col_w, [3000, 350])
            if sub:
                self.add("head_right", "title_sub", sub)
        elif style == "shadow":
            bf = self.fills.get(S(0.4, NAVY_DARK), S(2.0, NAVY_DARK), S(0.4, NAVY_DARK), S(2.0, NAVY_DARK))
            inner = (self.cell_p("tc", "title_sub", sub) if sub else "") + self.cell_p("tc", "title", title)
            self.tbl([(0, 0, 1, 1, inner, bf)], 1, 1, [self.text_w], [5600 if sub else 3600])
        elif style == "tricolor":
            self.add("head_left", "note", date or "[연도]. [월].")
            if sub:
                self.add("head_center", "title_sub", sub)
            self.add("center", "title", title)
            col_w = self.widths([70, 10, 20])
            cells = [(0, 0, 1, 1, self.cell_p("tc", "tiny", ""), self.fills.get(None, None, None, None, NAVY_DARK)),
                     (0, 1, 1, 1, self.cell_p("tc", "tiny", ""), self.fills.get(None, None, None, None, TRI_ORANGE)),
                     (0, 2, 1, 1, self.cell_p("tc", "tiny", ""), self.fills.get(None, None, None, None, TRI_GREEN))]
            self.tbl(cells, 1, 3, col_w, [500])
        elif style == "navytop":
            none = self.fills.get(None, None, None, None)
            navy = self.fills.get(None, None, None, None, NAVY_DARK)
            bottom_dbl = self.fills.get(None, None, None, DBL)
            col_w = self.widths([30, 40, 30])
            inner = (self.cell_p("tc", "title_sub", sub) if sub else "") + self.cell_p("tc", "head_title_wide", title)
            cells = [(0, 0, 1, 1, self.cell_p("tc", "tiny", ""), none),
                     (0, 1, 1, 1, self.cell_p("tc", "tiny", ""), navy),
                     (0, 2, 1, 1, self.cell_p("tc", "tiny", ""), none),
                     (1, 0, 1, 3, inner, bottom_dbl)]
            self.tbl(cells, 2, 3, col_w, [500, 4400 if sub else 3200])
        elif style == "label":
            if sub:
                self.add("head_left", "title_sub", sub)
            tag_bf = self.fills.get(S(0.12, BAR_COLOR), S(0.12, BAR_COLOR), S(0.12, BAR_COLOR), S(0.12, BAR_COLOR), BAR_COLOR)
            box_bf = self.fills.get(THIN, THIN, THIN, THIN)
            col_w = self.widths([18, 82])
            cells = [(0, 0, 1, 1, self.cell_p("tc", "head_label_tag", "[보 고]"), tag_bf),
                     (0, 1, 1, 1, self.cell_p("tc", "title", title), box_bf)]
            self.tbl(cells, 1, 2, col_w, [3200])
        else:
            raise ValueError("알 수 없는 head 모양 : %r" % style)

    def cover_box(self, sub, title):
        """표지 제목 상자 : 위 · 아래 검은 띠(2.35mm 칠한 줄) 사이에 사업명과 제목"""
        bar = self.fills.get(None, None, None, None, "#000000")
        none = self.fills.get(None, None, None, None)
        inner = self.cell_p("tc", "cv_sub", sub) + self.cell_p("tc", "cv_title", title)
        cells = [(0, 0, 1, 1, self.cell_p("tc", "tiny", ""), bar), (1, 0, 1, 1, inner, none),
                 (2, 0, 1, 1, self.cell_p("tc", "tiny", ""), bar)]
        self.tbl(cells, 3, 1, [self.text_w], [666, 9000, 666], para="center")

    def summary_box(self, text):
        bf = self.fills.get(THIN, THIN, THIN, THIN, BOX_FILL)
        self.tbl([(0, 0, 1, 1, self.cell_p("boxp", "body", text), bf)], 1, 1, [self.text_w], [2600], para="barp")

    def bar(self, spec):
        """큰 제목 막대. 문자열이면 기본(로마 숫자 · 남색), dict 이면 파랑 띠형(style='blue') 또는 지정 번호(no)."""
        if isinstance(spec, dict):
            title = spec["title"]
            if spec.get("style") == "blue":
                self.bar_no += 1
                no = spec.get("no") or str(self.bar_no)
                w = [3000, self.text_w - 3000]
                cells = [(0, 0, 1, 1, self.cell_p("tc", "bar_no", no), self.fills.get(None, None, None, None, BAR_BLUE)),
                         (0, 1, 1, 1, self.cell_p("tl", "bar", title), self.fills.get(None, None, None, S(0.4, BAR_BLUE), BAR_BLUE_BG))]
                self.tbl(cells, 1, 2, w, [2850], para="barp")
                return
            no = spec.get("no")
            if no is None:
                no = ROMAN[self.bar_no]
                self.bar_no += 1
            no_w = 5400 if len(no) > 2 else 3000
            gap_w = 1000 if len(no) > 2 else 1300
            w = [no_w, gap_w, self.text_w - no_w - gap_w]
            cells = [(0, 0, 1, 1, self.cell_p("tc", "bar_no", no), self.fills.get(None, None, None, None, BAR_COLOR)),
                     (0, 1, 1, 1, self.cell_p("tl", "bar", ""), self.fills.get(None, None, None, None)),
                     (0, 2, 1, 1, self.cell_p("tl", "bar", title), self.fills.get(None, None, None, S(0.4, BAR_LINE)))]
            self.tbl(cells, 1, 3, w, [2850], para="barp")
            return
        no = ROMAN[self.bar_no]
        self.bar_no += 1
        w = [3000, 1300, self.text_w - 4300]
        cells = [(0, 0, 1, 1, self.cell_p("tc", "bar_no", no), self.fills.get(None, None, None, None, BAR_COLOR)),
                 (0, 1, 1, 1, self.cell_p("tl", "bar", ""), self.fills.get(None, None, None, None)),
                 (0, 2, 1, 1, self.cell_p("tl", "bar", spec), self.fills.get(None, None, None, S(0.4, BAR_LINE)))]
        self.tbl(cells, 1, 3, w, [2850], para="barp")

    def shadow_box(self, sub, title, width=44600, height=8400, dx=700, dy=600, shadow_color=SHADOW,
                   sub_char="a_sub", title_char="a_title", para="tc"):
        """조치결과서 표지 · 그림자 상자 : 그림자(짙은 바탕) 위에 흰 상자, 두 상자를 묶은 개체"""
        self.sid += 1
        cid = 1999 if self.sid == 1 else 1999 + self.sid * 10
        rbase = 0 if self.sid == 1 else self.sid * 10
        W, H = width, height
        fw, fh = W - dx, H - dy

        def geo(x, y, w, h):
            return ('<hp:offset x="%d" y="%d"/><hp:orgSz width="%d" height="%d"/><hp:curSz width="%d" height="%d"/>'
                    '<hp:flip horizontal="0" vertical="0"/><hp:rotationInfo angle="0" centerX="%d" centerY="%d" '
                    'rotateimage="0"/><hp:renderingInfo><hc:transMatrix e1="1" e2="0" e3="%d" e4="0" e5="1" e6="%d"/>'
                    '<hc:scaMatrix e1="1" e2="0" e3="0" e4="0" e5="1" e6="0"/>'
                    '<hc:rotMatrix e1="1" e2="0" e3="0" e4="0" e5="1" e6="0"/></hp:renderingInfo>'
                    % (x, y, w, h, w, h, w // 2, h // 2, x, y))

        def rect(n, x, y, w, h, line, color, text=""):
            rn = rbase + n
            return ('<hp:rect id="%d" zOrder="%d" numberingType="NONE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" '
                    'lock="0" dropcapstyle="None" href="" groupLevel="1" instid="%d" ratio="0">%s'
                    '<hp:lineShape color="#000000" width="%d" style="SOLID" endCap="FLAT" headStyle="NORMAL" '
                    'tailStyle="NORMAL" headfill="1" tailfill="1" headSz="SMALL_SMALL" tailSz="SMALL_SMALL" '
                    'outlineStyle="NORMAL" alpha="0"/><hc:fillBrush><hc:winBrush faceColor="%s" hatchColor="#000000" '
                    'alpha="0"/></hc:fillBrush><hp:shadow type="NONE" color="#000000" offsetX="0" offsetY="0" alpha="0"/>'
                    '%s<hc:pt0 x="0" y="0"/><hc:pt1 x="%d" y="0"/><hc:pt2 x="%d" y="%d"/><hc:pt3 x="0" y="%d"/></hp:rect>'
                    % (rn, n, 2000 + rn, geo(x, y, w, h), line, color, text, w, w, h, h))

        inner_p = (self.cell_p(para, sub_char, sub) if sub else "") + self.cell_p(para, title_char, title)
        text = ('<hp:drawText lastWidth="%d" name="" editable="0"><hp:subList id="" textDirection="HORIZONTAL" '
                'lineWrap="BREAK" vertAlign="CENTER" linkListIDRef="0" linkListNextIDRef="0" textWidth="0" '
                'textHeight="0" hasTextRef="0" hasNumRef="0">%s</hp:subList>'
                '<hp:textMargin left="284" right="284" top="284" bottom="284"/></hp:drawText>'
                % (fw, inner_p))
        x = ('<hp:container id="%d" zOrder="0" numberingType="PICTURE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" '
             'lock="0" dropcapstyle="None" href="" groupLevel="0" instid="%d">%s%s%s'
             '<hp:sz width="%d" widthRelTo="ABSOLUTE" height="%d" heightRelTo="ABSOLUTE" protect="0"/>'
             '<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" '
             'vertRelTo="PARA" horzRelTo="COLUMN" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
             '<hp:outMargin left="0" right="0" top="0" bottom="0"/></hp:container>'
             % (cid, cid, geo(0, 0, W, H), rect(0, dx, dy, fw, fh, 56, shadow_color),
                rect(1, 0, 0, fw, fh, 84, "#FFFFFF", text), W, H))
        self.parts.append(self.p("center", [], extra=x))

    def gap(self, size):
        """표지의 빈 칸 : 빈 줄 여러 개 대신 위 간격 하나(gap_s · gap_m · gap_l)"""
        self.parts.append(self.p("gap_" + size, [("blank", "")]))

    def vgap(self, mm):
        """지정한 mm 만큼 세로 빈 간격을 둔다(쪽 안 위치 고정용)."""
        prev = max(0, round(MM * mm) - 100)
        self.parts.append(self.p(("CENTER", 0, 0, prev, 0, 100), [("tiny", "")]))

    def _side(self, v):
        if v is None:
            return None
        if isinstance(v, str):
            presets = {
                "none": None,
                "thin": THIN,
                "med": S(0.4),
                "thick": S(1.5),
                "dbl": DBL,
                "dot": ("DOT", 0.12, "#666666"),
            }
            if v in presets:
                return presets[v]
            raise ValueError("알 수 없는 선 이름 : %r" % v)
        return (v[0], v[1], v[2])

    def grid_box(self, spec):
        """쪽 안 치수(mm)와 칸 위치가 고정된 표(표지 · 책등 · 라벨 · CD 자켓용)."""
        col_w = [round(MM * w) for w in spec["cols_mm"]]
        row_h = [round(MM * h) for h in spec["rows_mm"]]
        n_cols, n_rows = len(col_w), len(row_h)
        outer = self._side(spec.get("outer"))
        inner = self._side(spec.get("inner"))
        def_m = spec.get("margin_mm", [1.8, 1.8, 0.5, 0.5])
        def_m_hu = [round(MM * v) for v in def_m]
        align_map = {"l": "LEFT", "c": "CENTER", "r": "RIGHT"}

        taken = [[False] * n_cols for _ in range(n_rows)]
        cell_specs = []
        for c in spec.get("cells", []):
            r0, c0 = c["r"], c["c"]
            rs, cs = c.get("rs", 1), c.get("cs", 1)
            for rr in range(r0, r0 + rs):
                for cc in range(c0, c0 + cs):
                    taken[rr][cc] = True
            cell_specs.append((r0, c0, rs, cs, c))
        for r in range(n_rows):
            for c in range(n_cols):
                if not taken[r][c]:
                    cell_specs.append((r, c, 1, 1, {}))
        cell_specs.sort(key=lambda x: (x[0], x[1]))

        self.tid += 1
        rows_xml = []
        for r in range(n_rows):
            tcs = []
            for r0, c0, rs, cs, cd in cell_specs:
                if r0 != r:
                    continue
                r1, c1 = r0 + rs, c0 + cs
                b_ov = cd.get("b") or {}
                b_all = self._side(b_ov["all"]) if "all" in b_ov else None

                def pick(side_key, is_edge):
                    if side_key in b_ov:
                        return self._side(b_ov[side_key])
                    if "all" in b_ov:
                        return b_all
                    return outer if is_edge else inner

                bf = self.fills.get(
                    pick("l", c0 == 0),
                    pick("r", c1 == n_cols),
                    pick("t", r0 == 0),
                    pick("b", r1 == n_rows),
                    cd.get("fill"),
                )
                raw_t = cd.get("t")
                if raw_t is None or raw_t == "" or raw_t == []:
                    inner_xml = self.cell_p(("CENTER", 0, 0, 0, 0, 100), "tiny", "")
                    m_hu = [0, 0, 0, 0] if "margin_mm" not in cd else [round(MM * v) for v in cd["margin_mm"]]
                else:
                    lines = raw_t if isinstance(raw_t, list) else [raw_t]
                    parts = []
                    base_font = cd.get("font", "HY")
                    base_size = cd.get("size", 12)
                    base_bold = cd.get("bold", False)
                    base_color = cd.get("color", "#000000")
                    base_u = cd.get("u", False)
                    base_a = cd.get("a", "c")
                    base_ls = cd.get("ls", 130)
                    for ln in lines:
                        if isinstance(ln, dict):
                            txt = ln.get("t", "")
                            f_idx = FONT_KEY[ln.get("font", base_font)]
                            sz = ln.get("size", base_size)
                            bd = ln.get("bold", base_bold)
                            col = ln.get("color", base_color)
                            ul = ln.get("u", base_u)
                            al = align_map[ln.get("a", base_a)]
                            ls = ln.get("ls", base_ls)
                            prev_hu = round(ln.get("prev_pt", 0) * 100)
                            nxt_hu = round(ln.get("next_pt", 0) * 100)
                            left_hu = round(MM * ln.get("left_mm", 0))
                        else:
                            txt = ln
                            f_idx = FONT_KEY[base_font]
                            sz = base_size
                            bd = base_bold
                            col = base_color
                            ul = base_u
                            al = align_map[base_a]
                            ls = base_ls
                            prev_hu, nxt_hu, left_hu = 0, 0, 0
                        cspec = (f_idx, sz, bd, col, 0, ul)
                        pspec = (al, left_hu, 0, prev_hu, nxt_hu, ls)
                        parts.append(self.cell_p(pspec, cspec, txt))
                    inner_xml = "".join(parts)
                    m_hu = [round(MM * v) for v in cd["margin_mm"]] if "margin_mm" in cd else def_m_hu

                w = sum(col_w[c0:c1])
                h = sum(row_h[r0:r1])
                tdir = cd.get("dir", "HORIZONTAL")
                va = cd.get("va", "CENTER")
                tcs.append(
                    '<hp:tc name="" header="0" hasMargin="1" protect="0" editable="0" dirty="0" '
                    'borderFillIDRef="%d"><hp:subList id="" textDirection="%s" lineWrap="BREAK" '
                    'vertAlign="%s" linkListIDRef="0" linkListNextIDRef="0" textWidth="0" textHeight="0" '
                    'hasTextRef="0" hasNumRef="0">%s</hp:subList><hp:cellAddr colAddr="%d" rowAddr="%d"/>'
                    '<hp:cellSpan colSpan="%d" rowSpan="%d"/><hp:cellSz width="%d" height="%d"/>'
                    '<hp:cellMargin left="%d" right="%d" top="%d" bottom="%d"/></hp:tc>'
                    % (bf, tdir, va, inner_xml, c0, r0, cs, rs, w, h, m_hu[0], m_hu[1], m_hu[2], m_hu[3])
                )
            rows_xml.append("<hp:tr>%s</hp:tr>" % "".join(tcs))

        tbl_xml = (
            '<hp:tbl id="%d" zOrder="%d" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" '
            'lock="0" dropcapstyle="None" pageBreak="CELL" repeatHeader="0" rowCnt="%d" colCnt="%d" '
            'cellSpacing="0" borderFillIDRef="1" noAdjust="0">'
            '<hp:sz width="%d" widthRelTo="ABSOLUTE" height="%d" heightRelTo="ABSOLUTE" protect="0"/>'
            '<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" '
            'vertRelTo="PARA" horzRelTo="COLUMN" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
            '<hp:outMargin left="0" right="0" top="0" bottom="0"/>'
            '<hp:inMargin left="%d" right="%d" top="%d" bottom="%d"/>%s</hp:tbl>'
            % (1000 + self.tid, self.tid, n_rows, n_cols, sum(col_w), sum(row_h),
               def_m_hu[0], def_m_hu[1], def_m_hu[2], def_m_hu[3], "".join(rows_xml))
        )
        p_al = align_map.get(spec.get("align", "c"), "CENTER")
        self.parts.append(self.p((p_al, 0, 0, 0, 0, 100), [], extra=tbl_xml))

    def org_table(self, orgs):
        """표지 맨 아래 수행사 : 선 없는 2열 표 「(주) │ 이름」"""
        bf = self.fills.get(None, None, None, None)
        cells = []
        for r, name in enumerate(orgs):
            cells.append((r, 0, 1, 1, self.cell_p("tc", "cv_org", "(주)"), bf))
            cells.append((r, 1, 1, 1, self.cell_p("tl", "cv_org", name), bf))
        self.tbl(cells, len(orgs), 2, [2600, 14000], [1900] * len(orgs), para="center")

    def page_break(self):
        self.next_break = True
        self.next_ctrl += '<hp:ctrl><hp:newNum num="1" numType="PAGE"/></hp:ctrl>'

    def xml(self):
        return XML + "<hs:sec %s>%s</hs:sec>" % (NS, "".join(self.parts))


def kind(line):
    """줄 맨 앞 기호 → (문단 모양, 글자 모양)"""
    if line.startswith(("□", "⇒")):
        return "h1", "h1"
    if line.startswith(("○", "◦", "❍")):
        return "h2", "body"
    if line.startswith("- "):
        return "h3", "body"
    if line.startswith("※"):
        return "note", "note"
    if line.startswith("주)"):
        return "fnote", "note"
    if line.startswith("(단위"):
        return "unit", "note"
    if line.startswith("붙임"):
        return "attach", "body"
    return "body", "body"


def build_cover(d, cv, head=None):
    if cv["type"] == "report":  # 공정보고 등 : 상자 제목 → 가운데 날짜 → 맨 아래 수행사
        d.gap("m")
        if head:
            d.head_box(head, cv["sub"], cv["title"], date=cv.get("date"))
        else:
            d.cover_box(cv["sub"], cv["title"])
        d.gap("l")
        d.add("center", "cv_date", cv["date"])
        d.gap("l")
        d.org_table(cv["orgs"])
    else:  # 조치결과서 : 그림자 상자 → 날짜 → 발주처
        d.gap("s")
        if head:
            d.head_box(head, cv["sub"], cv["title"], date=cv.get("date"))
        else:
            d.shadow_box(cv["sub"], cv["title"])
        d.gap("m")
        d.add("center", "a_date", cv["date"])
        d.gap("m")
        d.add("center", "a_client", cv["client"])
    d.page_break()


def build_section(form):
    d = Doc(form)
    head = form.get("head")
    if head is not None and head not in HEAD_KEYS:
        raise ValueError("알 수 없는 head 모양 : %r" % head)
    has_title_box = any(isinstance(i, dict) and "title_box" in i for i in form["body"])
    cover_head = None
    if head:
        if has_title_box:
            pass
        elif form.get("cover"):
            cover_head = head
        else:
            sys.stderr.write("경고 : %s 에는 title_box 나 cover 가 없어 head(%s) 를 적용하지 않음\n" % (form["key"], head))
    if form.get("cover"):
        build_cover(d, form["cover"], head=cover_head)
    head_used = False
    for item in form["body"]:
        if isinstance(item, str):
            d.add(*kind(item), item)
        elif "title_box" in item:
            tb = item["title_box"]
            if head and not head_used:
                d.head_box(head, tb.get("sub"), tb["title"])
                head_used = True
            else:
                d.title_box(tb.get("sub"), tb["title"])
        elif "head_box" in item:
            hb = item["head_box"]
            d.head_box(hb["style"], hb.get("sub"), hb["title"], date=hb.get("date"))
        elif "summary" in item:
            d.summary_box(item["summary"])
        elif "bar" in item:
            d.bar(item["bar"])
        elif "table" in item:
            d.table(item["table"])
        elif "line" in item:  # 글자 · 문단 모양을 정해 쓰는 줄
            if item.get("page_break"):
                d.next_break = True
            ch = item["char"]
            if isinstance(ch, dict):
                ch = (FONT_KEY[ch.get("font", "MJ")], ch.get("size", 12), ch.get("bold", False), ch.get("color", "#000000"))
            pa = item.get("para", "body")
            if isinstance(pa, dict):
                al_map = {"l": "LEFT", "c": "CENTER", "r": "RIGHT", "j": "JUSTIFY"}
                pa = (
                    al_map.get(pa.get("a", "l"), "LEFT"),
                    round(MM * pa.get("left_mm", 0)),
                    round(MM * pa.get("hang_mm", 0)),
                    round(pa.get("prev_pt", 0) * 100),
                    round(pa.get("next_pt", 0) * 100),
                    pa.get("ls", 160),
                )
            d.add(pa, ch, item["line"])
        elif "toc" in item:
            d.toc_line(item["toc"])
        elif "page_break" in item:
            d.next_break = True
        elif "vgap" in item:
            d.vgap(item["vgap"])
        elif "grid_box" in item:
            d.grid_box(item["grid_box"])
        else:
            raise ValueError("모르는 항목 : %r" % item)
    return d.xml(), d.fills, d.extra_chars, d.extra_paras, d.extra_tabs


def plain_text(form):
    out = []

    def flat(c):
        c = c["t"] if isinstance(c, dict) else c
        return " ".join(c) if isinstance(c, list) else c

    def cells(t):
        for row in t["rows"]:
            yield " | ".join(flat(c) for c in row)

    cv = form.get("cover")
    if cv:
        out += [cv["sub"], cv["title"], cv["date"]] + cv.get("orgs", []) + ([cv["client"]] if "client" in cv else [])
    for item in form["body"]:
        if isinstance(item, str):
            out.append(item)
        elif "table" in item:
            out += list(cells(item["table"]))
        elif "bar" in item:
            b = item["bar"]
            if isinstance(b, dict):
                out.append(" ".join(x for x in (b.get("no"), b.get("title")) if x))
            else:
                out.append(b)
        elif "head_box" in item:
            hb = item["head_box"]
            out.append(" ".join(x for x in (hb.get("sub"), hb.get("title")) if x))
        elif "vgap" in item or set(item) == {"page_break"}:
            continue
        elif "toc" in item:
            t = item["toc"]
            out.append(" ".join(x for x in (t.get("left"), t.get("right")) if x))
        elif "grid_box" in item:
            for c in item["grid_box"].get("cells", []):
                raw = c.get("t")
                if not raw:
                    continue
                items = raw if isinstance(raw, list) else [raw]
                for ln in items:
                    txt = ln.get("t", "") if isinstance(ln, dict) else ln
                    if txt:
                        out.append(txt)
        else:
            v = item.get("title_box") or item.get("summary") or item.get("line")
            out.append(" ".join(v.values()) if isinstance(v, dict) else v)
    return "\n".join(out)


def package(form):
    """{zip 안 이름: 내용}. 순서도 이대로 쓴다(mimetype 이 맨 앞)."""
    section, fills, extra_chars, extra_paras, extra_tabs = build_section(form)
    title = escape(form["name"])
    hpf = (XML + '<opf:package %s version="" unique-identifier="" id=""><opf:metadata><opf:title>%s</opf:title>'
           '<opf:language>ko</opf:language><opf:meta name="creator" content="text">%s</opf:meta>'
           '<opf:meta name="subject" content="text"/><opf:meta name="description" content="text"/>'
           '<opf:meta name="lastsaveby" content="text">%s</opf:meta>'
           '<opf:meta name="CreatedDate" content="text">2026-01-01T00:00:00Z</opf:meta>'
           '<opf:meta name="ModifiedDate" content="text">2026-01-01T00:00:00Z</opf:meta>'
           '<opf:meta name="keyword" content="text"/></opf:metadata><opf:manifest>'
           '<opf:item id="header" href="Contents/header.xml" media-type="application/xml"/>'
           '<opf:item id="section0" href="Contents/section0.xml" media-type="application/xml"/>'
           '<opf:item id="settings" href="settings.xml" media-type="application/xml"/></opf:manifest>'
           '<opf:spine><opf:itemref idref="header" linear="yes"/><opf:itemref idref="section0" linear="yes"/>'
           '</opf:spine></opf:package>' % (NS, title, AUTHOR, AUTHOR))
    rdf = (XML + '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
           '<rdf:Description rdf:about=""><ns0:hasPart xmlns:ns0="http://www.hancom.co.kr/hwpml/2016/meta/pkg#" '
           'rdf:resource="Contents/header.xml"/></rdf:Description>'
           '<rdf:Description rdf:about="Contents/header.xml"><rdf:type '
           'rdf:resource="http://www.hancom.co.kr/hwpml/2016/meta/pkg#HeaderFile"/></rdf:Description>'
           '<rdf:Description rdf:about=""><ns0:hasPart xmlns:ns0="http://www.hancom.co.kr/hwpml/2016/meta/pkg#" '
           'rdf:resource="Contents/section0.xml"/></rdf:Description>'
           '<rdf:Description rdf:about="Contents/section0.xml"><rdf:type '
           'rdf:resource="http://www.hancom.co.kr/hwpml/2016/meta/pkg#SectionFile"/></rdf:Description>'
           '<rdf:Description rdf:about=""><rdf:type '
           'rdf:resource="http://www.hancom.co.kr/hwpml/2016/meta/pkg#Document"/></rdf:Description></rdf:RDF>')
    return [
        ("mimetype", b"application/hwp+zip"),
        ("version.xml", (XML + '<hv:HCFVersion xmlns:hv="http://www.hancom.co.kr/hwpml/2011/version" '
                         'tagetApplication="WORDPROCESSOR" major="5" minor="1" micro="1" buildNumber="0" os="1" '
                         'xmlVersion="1.4" application="%s" appVersion="1.0"/>' % AUTHOR).encode("utf-8")),
        ("Contents/header.xml", header_xml(fills, extra_chars, extra_paras, extra_tabs).encode("utf-8")),
        ("Contents/section0.xml", section.encode("utf-8")),
        ("Preview/PrvText.txt", plain_text(form).encode("utf-8")),
        ("settings.xml", (XML + '<ha:HWPApplicationSetting xmlns:ha="http://www.hancom.co.kr/hwpml/2011/app" '
                          'xmlns:config="urn:oasis:names:tc:opendocument:xmlns:config:1.0">'
                          '<ha:CaretPosition listIDRef="0" paraIDRef="0" pos="0"/></ha:HWPApplicationSetting>'
                          ).encode("utf-8")),
        ("META-INF/container.rdf", rdf.encode("utf-8")),
        ("Contents/content.hpf", hpf.encode("utf-8")),
        ("META-INF/container.xml", (XML + '<ocf:container xmlns:ocf="urn:oasis:names:tc:opendocument:xmlns:container" '
                                    'xmlns:hpf="http://www.hancom.co.kr/schema/2011/hpf"><ocf:rootfiles>'
                                    '<ocf:rootfile full-path="Contents/content.hpf" media-type="application/hwpml-package+xml"/>'
                                    '<ocf:rootfile full-path="Preview/PrvText.txt" media-type="text/plain"/>'
                                    '<ocf:rootfile full-path="META-INF/container.rdf" media-type="application/rdf+xml"/>'
                                    '</ocf:rootfiles></ocf:container>').encode("utf-8")),
        ("META-INF/manifest.xml", (XML + '<odf:manifest xmlns:odf="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0"/>'
                                   ).encode("utf-8")),
    ]


def write(form, out_dir, filename=None):
    path = Path(out_dir) / (filename or (form["key"] + ".hwpx"))
    path.parent.mkdir(parents=True, exist_ok=True)
    # 어느 PC · 시간대 · Python 에서도 같은 바이트 : 시각 고정, 압축 안 함(zlib 판마다 deflate 결과가 다름),
    # 만든 시스템 · 판 · 속성 고정
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as z:
        for name, data in package(form):
            info = zipfile.ZipInfo(name, FIXED_TIME)
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = 0
            info.create_version = 20
            info.extract_version = 20
            info.flag_bits = 0
            info.external_attr = 0
            info.internal_attr = 0
            info.comment = b""
            info.extra = b""
            z.writestr(info, data)
    return path


def load():
    """줄바꿈(CRLF · LF)과 BOM 에 상관없이 읽는다."""
    text = SPEC.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    return json.loads(text)["forms"]


def load_covers():
    """표지 틀 정의(covers.json)를 읽는다."""
    if not COVER_SPEC.exists():
        return []
    text = COVER_SPEC.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    return json.loads(text)["covers"]


def load_deliverables():
    """성과품 본문 서식 틀 정의(deliverables.json)를 읽는다."""
    if not DELIV_SPEC.exists():
        return []
    text = DELIV_SPEC.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    return json.loads(text)["deliverables"]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="보고자료 · 표지 · 성과품 본문 한글(HWPX) 틀 만들기")
    ap.add_argument("--out", default=None, help="출력 폴더(지정하지 않으면 기본 assets/forms · covers · deliverables)")
    ap.add_argument("--covers", action="store_true", help="표지 틀(covers.json)만 따로 만든다")
    ap.add_argument("--deliverables", action="store_true", help="성과품 본문 틀(deliverables.json)만 따로 만든다")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--list-heads", action="store_true", help="맨 위 제목 모양 8가지 목록 출력")
    ap.add_argument("--form", help="한 틀만 다시 만들 때 틀 키")
    ap.add_argument("--head", choices=HEAD_KEYS, help="맨 위 제목 모양 키 (--form 과 함께 사용)")
    a = ap.parse_args()
    if a.list_heads:
        for i, (k, label) in enumerate(HEAD_STYLES, 1):
            print("%d  %-10s %s" % (i, k, label))
        return 0
    forms = load()
    covers = load_covers()
    deliverables = load_deliverables()
    if a.list:
        if a.covers:
            for c in covers:
                print("%-11s %-4s %-3s %s" % (c["key"], c["group"], c["paper"], c["name"]))
        elif a.deliverables:
            for d in deliverables:
                print("%-15s %-6s %-3s %s" % (d["key"], d["group"], d["paper"], d["name"]))
        else:
            for f in forms:
                print("%-11s %s" % (f["key"], f["name"]))
        return 0
    if a.head and not a.form:
        ap.error("--head 는 --form 과 함께 지정해야 함")
    if a.form:
        pool = {}
        if a.covers:
            pool.update({c["key"]: (c, COVERS_OUT) for c in covers})
        elif a.deliverables:
            pool.update({d["key"]: (d, DELIV_OUT) for d in deliverables})
        else:
            pool.update({c["key"]: (c, COVERS_OUT) for c in covers})
            pool.update({d["key"]: (d, DELIV_OUT) for d in deliverables})
            pool.update({f["key"]: (f, OUT) for f in forms})
        if a.form not in pool:
            sys.stderr.write("알 수 없는 틀 키 : %s (--list 로 확인)\n" % a.form)
            return 2
        f, default_out = pool[a.form]
        f = dict(f)
        filename = None
        if a.head:
            f["head"] = a.head
            filename = "%s_%s.hwpx" % (f["key"], a.head)
        p = write(f, a.out or str(default_out), filename=filename)
        print("만듦 : %s (%s)" % (p.name, f["name"]))
        return 0
    if a.covers:
        out_dir = a.out or str(COVERS_OUT)
        for c in covers:
            p = write(c, out_dir)
            print("만듦 : %s (%s)" % (p.name, c["name"]))
        return 0
    if a.deliverables:
        out_dir = a.out or str(DELIV_OUT)
        for d in deliverables:
            p = write(d, out_dir)
            print("만듦 : %s (%s)" % (p.name, d["name"]))
        return 0
    out_dir = a.out or str(OUT)
    for f in forms:
        p = write(f, out_dir)
        print("만듦 : %s (%s)" % (p.name, f["name"]))
    if a.out is None:
        for c in covers:
            p = write(c, str(COVERS_OUT))
            print("만듦 : %s (%s)" % (p.name, c["name"]))
        for d in deliverables:
            p = write(d, str(DELIV_OUT))
            print("만듦 : %s (%s)" % (p.name, d["name"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
