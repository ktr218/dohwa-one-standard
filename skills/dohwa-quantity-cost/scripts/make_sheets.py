# -*- coding: utf-8 -*-
"""수량산출서 · 설계예산서 · 일위대가 엑셀(XLSX) 틀을 만든다. Python 표준 라이브러리만 쓴다.

    python make_sheets.py                   assets/sheets.json 의 틀 3종을 assets/sheets/ 에 만든다
    python make_sheets.py --out <폴더>       다른 폴더에 만든다(시험 · 견주기용)
    python make_sheets.py --book quantity   지정한 틀 하나만 만든다
    python make_sheets.py --list            틀과 시트 목록만 보인다

같은 JSON 이면 같은 바이트의 파일이 나온다(zip 시각 · 압축 방식 · docProps 고정).
"""
import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
SPEC = HERE.parent / "assets" / "sheets.json"
OUT = HERE.parent / "assets" / "sheets"
FIXED_TIME = (2026, 1, 1, 0, 0, 0)
FIXED_ISO = "2026-01-01T00:00:00Z"
AUTHOR = "DOHWA ONE Standard"
XML_DECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'

NS_SS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
NS_CT = "http://schemas.openxmlformats.org/package/2006/content-types"

NUM_FMTS = {
    "int": (164, "#,##0"),
    "dec1": (165, "#,##0.0"),
    "dec2": (166, "#,##0.00"),
    "dec3": (167, "#,##0.000"),
    "pct": (168, "0.00%"),
    "won": (169, '&quot;￦ &quot;#,##0'),
}


def col_to_idx(col):
    n = 0
    for ch in col:
        n = n * 26 + (ord(ch) - ord("A") + 1)
    return n


def idx_to_col(idx):
    out = []
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        out.append(chr(ord("A") + rem))
    return "".join(reversed(out))


def parse_ref(ref):
    m = re.fullmatch(r"([A-Z]+)(\d+)", ref)
    if not m:
        raise ValueError("잘못된 셀 주소 : %r" % ref)
    return int(m.group(2)), col_to_idx(m.group(1))


def parse_range(rng):
    a, b = rng.split(":")
    r1, c1 = parse_ref(a)
    r2, c2 = parse_ref(b)
    return r1, c1, r2, c2


class Styles:
    """엑셀 스타일(글꼴 · 채움 · 테두리 · 셀 서식) 모음."""

    def __init__(self, font_name):
        self.font_name = font_name
        # (size, bold)
        self.fonts = [
            (10, False),  # 0 : 기본
            (10, True),   # 1 : 굵은 본문
            (9, False),   # 2 : 표 본문
            (9, True),    # 3 : 표 머리 · 소계
            (16, True),   # 4 : 시트 제목
            (22, True),   # 5 : 간지 · 갑지 대제목
            (12, True),   # 6 : 갑지 항목
            (12, False),  # 7 : 갑지 본문
            (14, True),   # 8 : 간지 부제
        ]
        # fill: None / gray125 / hex
        self.fills = [None, "gray125", "FFD9D9D9", "FFE9E9E9", "FFFFFF97", "FFF2F2F2"]
        # border: (left, right, top, bottom) each None | "thin" | "medium" | "double"
        self.borders = [(None, None, None, None)]
        self.border_map = {self.borders[0]: 0}
        # xf: (font_id, fill_id, border_id, num_fmt_id, h_align, v_align, wrap)
        self.xfs = [(0, 0, 0, 0, None, "center", False)]
        self.xf_map = {self.xfs[0]: 0}

        self.presets = {
            "title_l": (4, 0, (None, None, None, None), 0, "left", "center", False),
            "title_c": (4, 0, (None, None, None, None), 0, "center", "center", False),
            "div_title": (5, 0, (None, None, None, None), 0, "center", "center", False),
            "div_sub": (8, 0, (None, None, None, None), 0, "center", "center", False),
            "meta_l": (2, 0, (None, None, None, None), 0, "left", "center", False),
            "meta_l_b": (3, 0, (None, None, None, None), 0, "left", "center", False),
            "meta_r": (2, 0, (None, None, None, None), 0, "right", "center", False),
            "th": (3, 2, ("thin", "thin", "medium", "double"), 0, "center", "center", True),
            "th_top": (3, 2, ("thin", "thin", "medium", "thin"), 0, "center", "center", True),
            "th_bot": (3, 2, ("thin", "thin", "thin", "double"), 0, "center", "center", True),
            "sec_l": (3, 5, ("thin", "thin", "thin", "thin"), 0, "left", "center", False),
            "td_l": (2, 0, ("thin", "thin", "thin", "thin"), 0, "left", "center", True),
            "td_c": (2, 0, ("thin", "thin", "thin", "thin"), 0, "center", "center", True),
            "td_c_b": (3, 0, ("thin", "thin", "thin", "thin"), 0, "center", "center", True),
            "td_r": (2, 0, ("thin", "thin", "thin", "thin"), 0, "right", "center", False),
            "td_int": (2, 0, ("thin", "thin", "thin", "thin"), 164, "right", "center", False),
            "td_dec1": (2, 0, ("thin", "thin", "thin", "thin"), 165, "right", "center", False),
            "td_dec2": (2, 0, ("thin", "thin", "thin", "thin"), 166, "right", "center", False),
            "td_dec3": (2, 0, ("thin", "thin", "thin", "thin"), 167, "right", "center", False),
            "td_pct": (2, 0, ("thin", "thin", "thin", "thin"), 168, "right", "center", False),
            "sub_c": (3, 3, ("thin", "thin", "thin", "thin"), 0, "center", "center", False),
            "sub_l": (3, 3, ("thin", "thin", "thin", "thin"), 0, "left", "center", False),
            "sub_r": (3, 3, ("thin", "thin", "thin", "thin"), 0, "right", "center", False),
            "sub_int": (3, 3, ("thin", "thin", "thin", "thin"), 164, "right", "center", False),
            "sub_dec2": (3, 3, ("thin", "thin", "thin", "thin"), 166, "right", "center", False),
            "sub_pct": (3, 3, ("thin", "thin", "thin", "thin"), 168, "right", "center", False),
            "tot_c": (3, 4, ("thin", "thin", "thin", "medium"), 0, "center", "center", False),
            "tot_l": (3, 4, ("thin", "thin", "thin", "medium"), 0, "left", "center", False),
            "tot_r": (3, 4, ("thin", "thin", "thin", "medium"), 0, "right", "center", False),
            "tot_int": (3, 4, ("thin", "thin", "thin", "medium"), 164, "right", "center", False),
            "tot_dec1": (3, 4, ("thin", "thin", "thin", "medium"), 165, "right", "center", False),
            "tot_dec2": (3, 4, ("thin", "thin", "thin", "medium"), 166, "right", "center", False),
            "tot_pct": (3, 4, ("thin", "thin", "thin", "medium"), 168, "right", "center", False),
            "cov_date": (1, 0, ("thin", "thin", "thin", "thin"), 0, "center", "center", False),
            "cov_th": (3, 2, ("thin", "thin", "thin", "thin"), 0, "center", "center", False),
            "cov_item": (6, 0, (None, None, None, None), 0, "left", "center", False),
            "cov_body": (7, 0, (None, None, None, None), 0, "left", "center", False),
            "cov_lbl": (6, 5, ("thin", "thin", "thin", "thin"), 0, "center", "center", False),
            "cov_amt_txt": (6, 0, ("thin", "thin", "thin", "thin"), 0, "left", "center", False),
            "cov_won": (6, 0, ("thin", "thin", "thin", "thin"), 169, "right", "center", False),
        }

    def border_id(self, sides):
        if sides not in self.border_map:
            self.border_map[sides] = len(self.borders)
            self.borders.append(sides)
        return self.border_map[sides]

    def xf_for(self, name, border_override=None):
        if name is None:
            spec = (0, 0, (None, None, None, None), 0, None, "center", False)
        else:
            spec = self.presets[name]
        f_id, fl_id, b_sides, num_id, ha, va, wrap = spec
        if border_override:
            b_sides = tuple(border_override[i] or b_sides[i] for i in range(4))
        b_id = self.border_id(b_sides)
        key = (f_id, fl_id, b_id, num_id, ha, va, wrap)
        if key not in self.xf_map:
            self.xf_map[key] = len(self.xfs)
            self.xfs.append(key)
        return self.xf_map[key]

    def xml(self):
        nf_xml = "".join(
            '<numFmt numFmtId="%d" formatCode="%s"/>' % (nid, code)
            for nid, code in NUM_FMTS.values()
        )
        font_xml = "".join(
            '<font>%s<sz val="%d"/><name val="%s"/><family val="2"/><charset val="129"/></font>'
            % ("<b/>" if bold else "", sz, escape(self.font_name))
            for sz, bold in self.fonts
        )
        fill_parts = []
        for f in self.fills:
            if f is None:
                fill_parts.append('<fill><patternFill patternType="none"/></fill>')
            elif f == "gray125":
                fill_parts.append('<fill><patternFill patternType="gray125"/></fill>')
            else:
                fill_parts.append(
                    '<fill><patternFill patternType="solid"><fgColor rgb="%s"/><bgColor indexed="64"/></patternFill></fill>' % f
                )
        border_parts = []
        for l, r, t, b in self.borders:
            s = ""
            for side_name, st in (("left", l), ("right", r), ("top", t), ("bottom", b)):
                if st:
                    s += '<%s style="%s"><color rgb="FF000000"/></%s>' % (side_name, st, side_name)
                else:
                    s += "<%s/>" % side_name
            border_parts.append("<border>%s<diagonal/></border>" % s)
        xf_parts = []
        for f_id, fl_id, b_id, num_id, ha, va, wrap in self.xfs:
            attrs = 'numFmtId="%d" fontId="%d" fillId="%d" borderId="%d" xfId="0"' % (num_id, f_id, fl_id, b_id)
            if num_id:
                attrs += ' applyNumberFormat="1"'
            if f_id:
                attrs += ' applyFont="1"'
            if fl_id:
                attrs += ' applyFill="1"'
            if b_id:
                attrs += ' applyBorder="1"'
            al = []
            if ha:
                al.append('horizontal="%s"' % ha)
            if va:
                al.append('vertical="%s"' % va)
            if wrap:
                al.append('wrapText="1"')
            if al:
                attrs += ' applyAlignment="1"'
                xf_parts.append("<xf %s><alignment %s/></xf>" % (attrs, " ".join(al)))
            else:
                xf_parts.append("<xf %s/>" % attrs)
        return (
            XML_DECL
            + '<styleSheet xmlns="%s">' % NS_SS
            + '<numFmts count="%d">%s</numFmts>' % (len(NUM_FMTS), nf_xml)
            + '<fonts count="%d">%s</fonts>' % (len(self.fonts), font_xml)
            + '<fills count="%d">%s</fills>' % (len(fill_parts), "".join(fill_parts))
            + '<borders count="%d">%s</borders>' % (len(border_parts), "".join(border_parts))
            + '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            + '<cellXfs count="%d">%s</cellXfs>' % (len(xf_parts), "".join(xf_parts))
            + '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
            + "</styleSheet>"
        )


class SharedStrings:
    def __init__(self):
        self.items = []
        self.index = {}
        self.total = 0

    def add(self, text):
        self.total += 1
        if text not in self.index:
            self.index[text] = len(self.items)
            self.items.append(text)
        return self.index[text]

    def xml(self):
        parts = []
        for s in self.items:
            pres = ' xml:space="preserve"' if (s.startswith(" ") or s.endswith(" ") or "\n" in s) else ""
            parts.append("<si><t%s>%s</t></si>" % (pres, escape(s)))
        return (
            XML_DECL
            + '<sst xmlns="%s" count="%d" uniqueCount="%d">%s</sst>'
            % (NS_SS, self.total, len(self.items), "".join(parts))
        )


def build_sheet_xml(sheet, styles, strings, is_first):
    cols = sheet["cols"]
    merges = sheet.get("merges", [])
    row_heights = {int(k): v for k, v in sheet.get("row_heights", {}).items()}

    # (r, c) -> dict(v=..., f=..., style=...)
    grid = {}
    for row_spec in sheet.get("rows", []):
        r = row_spec["r"]
        for col_letters, cell in row_spec["cells"].items():
            c = col_to_idx(col_letters)
            grid[(r, c)] = dict(cell)

    # 병합 영역 안 나머지 칸에도 대표 칸 스타일을 채워 테두리가 끊기지 않게 함
    for rng in merges:
        r1, c1, r2, c2 = parse_range(rng)
        top_left = grid.get((r1, c1))
        st = top_left.get("style") if top_left else None
        if st:
            for r in range(r1, r2 + 1):
                for c in range(c1, c2 + 1):
                    if (r, c) not in grid:
                        grid[(r, c)] = {"style": st}

    # 외곽 프레임(간지 · 갑지) 테두리 덧씌우기
    frame_edges = {}
    if "frame" in sheet:
        fr1, fc1, fr2, fc2 = parse_range(sheet["frame"]["ref"])
        fst = sheet["frame"].get("style", "medium")
        for r in range(fr1, fr2 + 1):
            for c in range(fc1, fc2 + 1):
                ov = [
                    fst if c == fc1 else None,
                    fst if c == fc2 else None,
                    fst if r == fr1 else None,
                    fst if r == fr2 else None,
                ]
                if any(ov):
                    frame_edges[(r, c)] = tuple(ov)
                    if (r, c) not in grid:
                        grid[(r, c)] = {}

    max_r = max((r for r, _ in grid), default=1)
    max_c = max(len(cols), max((c for _, c in grid), default=1))
    dim_ref = "A1:%s%d" % (idx_to_col(max_c), max_r)

    cols_xml = "".join(
        '<col min="%d" max="%d" width="%.2f" customWidth="1"/>' % (i, i, float(w))
        for i, w in enumerate(cols, 1)
    )

    by_row = {}
    for (r, c), cell in grid.items():
        by_row.setdefault(r, []).append((c, cell))

    rows_xml = []
    for r in sorted(set(by_row) | set(row_heights)):
        ht = row_heights.get(r)
        r_attr = 'r="%d"' % r
        if ht:
            r_attr += ' ht="%.1f" customHeight="1"' % float(ht)
        cells_xml = []
        for c, cell in sorted(by_row.get(r, []), key=lambda x: x[0]):
            addr = "%s%d" % (idx_to_col(c), r)
            xf_id = styles.xf_for(cell.get("style"), border_override=frame_edges.get((r, c)))
            if "f" in cell:
                cells_xml.append('<c r="%s" s="%d"><f>%s</f><v>0</v></c>' % (addr, xf_id, escape(cell["f"])))
            elif "v" in cell and cell["v"] is not None:
                val = cell["v"]
                if isinstance(val, (int, float)) and not isinstance(val, bool):
                    cells_xml.append('<c r="%s" s="%d"><v>%s</v></c>' % (addr, xf_id, val))
                else:
                    s_val = str(val)
                    if s_val == "":
                        cells_xml.append('<c r="%s" s="%d"/>' % (addr, xf_id))
                    else:
                        sid = strings.add(s_val)
                        cells_xml.append('<c r="%s" s="%d" t="s"><v>%d</v></c>' % (addr, xf_id, sid))
            else:
                cells_xml.append('<c r="%s" s="%d"/>' % (addr, xf_id))
        rows_xml.append("<row %s>%s</row>" % (r_attr, "".join(cells_xml)))

    merge_xml = ""
    if merges:
        merge_xml = '<mergeCells count="%d">%s</mergeCells>' % (
            len(merges),
            "".join('<mergeCell ref="%s"/>' % m for m in merges),
        )

    m = sheet.get("margins_mm", [15, 15, 18, 15, 8, 8])
    in_m = [v / 25.4 for v in m]
    orient = sheet.get("orientation", "portrait")
    fit_h = sheet.get("fit_height", 0)
    footer = sheet.get("footer", "")
    hf_xml = (
        "<headerFooter><oddFooter>%s</oddFooter></headerFooter>" % escape(footer)
        if footer else ""
    )
    tab_sel = ' tabSelected="1"' if is_first else ""

    return (
        XML_DECL
        + '<worksheet xmlns="%s" xmlns:r="%s">' % (NS_SS, NS_R)
        + '<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>'
        + '<dimension ref="%s"/>' % dim_ref
        + '<sheetViews><sheetView%s workbookViewId="0"/></sheetViews>' % tab_sel
        + '<sheetFormatPr defaultRowHeight="19"/>'
        + "<cols>%s</cols>" % cols_xml
        + "<sheetData>%s</sheetData>" % "".join(rows_xml)
        + merge_xml
        + '<pageMargins left="%.4f" right="%.4f" top="%.4f" bottom="%.4f" header="%.4f" footer="%.4f"/>'
        % (in_m[0], in_m[1], in_m[2], in_m[3], in_m[4], in_m[5])
        + '<pageSetup paperSize="9" orientation="%s" fitToWidth="1" fitToHeight="%d"/>' % (orient, fit_h)
        + hf_xml
        + "</worksheet>"
    )


def abs_range(rng):
    a, b = rng.split(":")
    r1, c1 = parse_ref(a)
    r2, c2 = parse_ref(b)
    return "$%s$%d:$%s$%d" % (idx_to_col(c1), r1, idx_to_col(c2), r2)


def abs_rows(row_rng):
    r1, r2 = row_rng.split(":")
    return "$%s:$%s" % (r1, r2)


def package_book(book, font_name):
    styles = Styles(font_name)
    strings = SharedStrings()
    sheets = book["sheets"]
    sheet_entries = []
    wb_sheets = []
    wb_rels = []
    ct_sheets = []
    defined = []
    sheet_names = []

    for idx, sh in enumerate(sheets, 1):
        xml = build_sheet_xml(sh, styles, strings, is_first=(idx == 1))
        sheet_entries.append(("xl/worksheets/sheet%d.xml" % idx, xml.encode("utf-8")))
        sname = sh["name"]
        sheet_names.append(sname)
        wb_sheets.append('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (escape(sname), idx, idx))
        wb_rels.append(
            '<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            'Target="worksheets/sheet%d.xml"/>' % (idx, idx)
        )
        ct_sheets.append(
            '<Override PartName="/xl/worksheets/sheet%d.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % idx
        )
        qname = "'%s'" % sname.replace("'", "''")
        if sh.get("print_area"):
            defined.append(
                '<definedName name="_xlnm.Print_Area" localSheetId="%d">%s!%s</definedName>'
                % (idx - 1, escape(qname), abs_range(sh["print_area"]))
            )
        if sh.get("print_titles"):
            defined.append(
                '<definedName name="_xlnm.Print_Titles" localSheetId="%d">%s!%s</definedName>'
                % (idx - 1, escape(qname), abs_rows(sh["print_titles"]))
            )

    n = len(sheets)
    wb_rels.append(
        '<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
        'Target="styles.xml"/>' % (n + 1)
    )
    wb_rels.append(
        '<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" '
        'Target="sharedStrings.xml"/>' % (n + 2)
    )

    content_types = (
        XML_DECL
        + '<Types xmlns="%s">' % NS_CT
        + '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        + '<Default Extension="xml" ContentType="application/xml"/>'
        + '<Override PartName="/xl/workbook.xml" '
          'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        + "".join(ct_sheets)
        + '<Override PartName="/xl/styles.xml" '
          'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        + '<Override PartName="/xl/sharedStrings.xml" '
          'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>'
        + '<Override PartName="/docProps/core.xml" '
          'ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        + '<Override PartName="/docProps/app.xml" '
          'ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
        + "</Types>"
    )
    root_rels = (
        XML_DECL
        + '<Relationships xmlns="%s">' % NS_PKG_REL
        + '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
          'Target="xl/workbook.xml"/>'
        + '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" '
          'Target="docProps/core.xml"/>'
        + '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" '
          'Target="docProps/app.xml"/>'
        + "</Relationships>"
    )
    core_xml = (
        XML_DECL
        + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
          'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
          'xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        + "<dc:title>%s</dc:title>" % escape(book["name"])
        + "<dc:creator>%s</dc:creator>" % AUTHOR
        + "<cp:lastModifiedBy>%s</cp:lastModifiedBy>" % AUTHOR
        + '<dcterms:created xsi:type="dcterms:W3CDTF">%s</dcterms:created>' % FIXED_ISO
        + '<dcterms:modified xsi:type="dcterms:W3CDTF">%s</dcterms:modified>' % FIXED_ISO
        + "</cp:coreProperties>"
    )
    app_xml = (
        XML_DECL
        + '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
          'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
        + "<Application>%s</Application>" % AUTHOR
        + "<TitlesOfParts><vt:vector size=\"%d\" baseType=\"lpstr\">%s</vt:vector></TitlesOfParts>"
        % (len(sheet_names), "".join("<vt:lpstr>%s</vt:lpstr>" % escape(s) for s in sheet_names))
        + "</Properties>"
    )
    def_xml = "<definedNames>%s</definedNames>" % "".join(defined) if defined else ""
    workbook_xml = (
        XML_DECL
        + '<workbook xmlns="%s" xmlns:r="%s">' % (NS_SS, NS_R)
        + "<sheets>%s</sheets>%s</workbook>" % ("".join(wb_sheets), def_xml)
    )
    workbook_rels = (
        XML_DECL + '<Relationships xmlns="%s">%s</Relationships>' % (NS_PKG_REL, "".join(wb_rels))
    )

    entries = [
        ("[Content_Types].xml", content_types.encode("utf-8")),
        ("_rels/.rels", root_rels.encode("utf-8")),
        ("docProps/core.xml", core_xml.encode("utf-8")),
        ("docProps/app.xml", app_xml.encode("utf-8")),
        ("xl/workbook.xml", workbook_xml.encode("utf-8")),
        ("xl/_rels/workbook.xml.rels", workbook_rels.encode("utf-8")),
        ("xl/styles.xml", styles.xml().encode("utf-8")),
        ("xl/sharedStrings.xml", strings.xml().encode("utf-8")),
    ]
    entries.extend(sheet_entries)
    return entries


def write_book(book, font_name, out_dir):
    path = Path(out_dir) / ("%s.xlsx" % book["key"])
    path.parent.mkdir(parents=True, exist_ok=True)
    # 같은 입력 = 같은 바이트 : 시각 고정 · 압축 방식 고정(ZIP_STORED) · zip 속성 고정
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as z:
        for name, data in package_book(book, font_name):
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


def load_spec(path=SPEC):
    text = Path(path).read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    return json.loads(text)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="수량산출서 · 설계예산서 · 일위대가 엑셀(XLSX) 틀 만들기")
    ap.add_argument("--out", default=str(OUT), help="출력 폴더(기본 assets/sheets)")
    ap.add_argument("--book", help="한 파일만 만들 때 키(quantity · estimate · unitprice)")
    ap.add_argument("--list", action="store_true", help="틀과 시트 목록 출력")
    args = ap.parse_args(argv)

    spec = load_spec()
    font_name = spec.get("font", "맑은 고딕")
    books = spec["books"]

    if args.list:
        for b in books:
            snames = " · ".join(s["name"] for s in b["sheets"])
            print("%-11s %-14s [%s]" % (b["key"], b["name"], snames))
        return 0

    if args.book:
        picked = [b for b in books if b["key"] == args.book]
        if not picked:
            sys.stderr.write("알 수 없는 엑셀 틀 키 : %s (--list 로 확인)\n" % args.book)
            return 2
        books = picked

    for b in books:
        p = write_book(b, font_name, args.out)
        print("만듦 : %s (%s, %d시트)" % (p.name, b["name"], len(b["sheets"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
