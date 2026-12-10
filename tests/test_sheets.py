"""수량산출서 · 설계예산서 · 일위대가 엑셀(XLSX) 틀 3종(dohwa-quantity-cost) 점검. 바깥 패키지 없이 돈다."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from tests.test_covers import FORBIDDEN_META
from tests.test_forms import NOT_ALLOWED, ROOT

QC_SKILL = ROOT / "skills" / "dohwa-quantity-cost"
SHEETS_DIR = QC_SKILL / "assets" / "sheets"
SPEC = json.loads((QC_SKILL / "assets" / "sheets.json").read_text(encoding="utf-8"))
SCRIPT = QC_SKILL / "scripts" / "make_sheets.py"

SS_NS = {
    "s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "ct": "http://schemas.openxmlformats.org/package/2006/content-types",
}

EXPECTED_BOOKS = {
    "quantity": ["간지", "총괄집계표", "산출근거", "관로조서"],
    "estimate": ["갑지", "원가계산서", "총괄표", "을지"],
    "unitprice": ["일위대가목록", "일위대가표", "단가산출근거", "자재단가대비표"],
}

EXTRA_FORBIDDEN = {
    "상용 프로그램 이름": r"\b(?:STmate|EMS|MIDAS|EPANET)\b",
}


def load_xlsx_sheets(path):
    """zip 안 workbook · sharedStrings · 시트별 XML 과 셀 값/수식/병합을 읽는다."""
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        names = set(z.namelist())
        for req in (
            "[Content_Types].xml",
            "_rels/.rels",
            "docProps/core.xml",
            "docProps/app.xml",
            "xl/workbook.xml",
            "xl/_rels/workbook.xml.rels",
            "xl/styles.xml",
            "xl/sharedStrings.xml",
        ):
            assert req in names, f"{req} 없음"

        ET.fromstring(z.read("[Content_Types].xml"))
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        styles = ET.fromstring(z.read("xl/styles.xml"))
        sst = ET.fromstring(z.read("xl/sharedStrings.xml"))
        shared = ["".join(t.text or "" for t in si.findall(".//s:t", SS_NS)) for si in sst.findall("s:si", SS_NS)]
        sheet_names = [el.attrib["name"] for el in wb.findall(".//s:sheets/s:sheet", SS_NS)]
        defined = [
            (el.attrib["name"], int(el.attrib.get("localSheetId", "-1")), el.text or "")
            for el in wb.findall(".//s:definedNames/s:definedName", SS_NS)
        ]

        sheets = {}
        for idx, sname in enumerate(sheet_names, 1):
            ws = ET.fromstring(z.read(f"xl/worksheets/sheet{idx}.xml"))
            cells = {}
            for c in ws.findall(".//s:sheetData/s:row/s:c", SS_NS):
                ref = c.attrib["r"]
                f_el = c.find("s:f", SS_NS)
                v_el = c.find("s:v", SS_NS)
                if f_el is not None:
                    cells[ref] = {"formula": f_el.text or "", "value": v_el.text if v_el is not None else None}
                elif c.attrib.get("t") == "s" and v_el is not None:
                    cells[ref] = {"text": shared[int(v_el.text)]}
                elif v_el is not None:
                    cells[ref] = {"number": v_el.text}
                else:
                    cells[ref] = {"empty": True}
            merges = [m.attrib["ref"] for m in ws.findall(".//s:mergeCells/s:mergeCell", SS_NS)]
            ps = ws.find("s:pageSetup", SS_NS)
            pm = ws.find("s:pageMargins", SS_NS)
            sheets[sname] = {
                "cells": cells,
                "merges": merges,
                "pageSetup": ps.attrib if ps is not None else {},
                "pageMargins": pm.attrib if pm is not None else {},
            }
        all_xml = " ".join(z.read(n).decode("utf-8", "replace") for n in z.namelist())
        fonts = {el.attrib["val"] for el in styles.findall(".//s:fonts/s:font/s:name", SS_NS)}
    return {
        "sheet_names": sheet_names,
        "defined": defined,
        "sheets": sheets,
        "fonts": fonts,
        "all_xml": all_xml,
    }


def parse_range(rng):
    def cell_rc(ref):
        m = re.fullmatch(r"([A-Z]+)(\d+)", ref)
        col = 0
        for ch in m.group(1):
            col = col * 26 + (ord(ch) - ord("A") + 1)
        return int(m.group(2)), col

    a, b = rng.split(":")
    r1, c1 = cell_rc(a)
    r2, c2 = cell_rc(b)
    return r1, c1, r2, c2


class Sheets(unittest.TestCase):
    def test_all_3_workbooks_exist_and_open_with_expected_sheets(self):
        self.assertEqual({p.stem for p in SHEETS_DIR.glob("*.xlsx")}, set(EXPECTED_BOOKS))
        self.assertEqual([b["key"] for b in SPEC["books"]], list(EXPECTED_BOOKS))
        for key, want_sheets in EXPECTED_BOOKS.items():
            with self.subTest(book=key):
                parsed = load_xlsx_sheets(SHEETS_DIR / f"{key}.xlsx")
                self.assertEqual(parsed["sheet_names"], want_sheets)
                self.assertEqual(parsed["fonts"], {SPEC["font"]})

    def test_headers_and_merges_match_spec(self):
        for book in SPEC["books"]:
            parsed = load_xlsx_sheets(SHEETS_DIR / f"{book['key']}.xlsx")
            for idx, sh in enumerate(book["sheets"]):
                sname = sh["name"]
                got = parsed["sheets"][sname]
                with self.subTest(book=book["key"], sheet=sname):
                    # 머리 행 글이 정의대로 들어 있음
                    head_rows = set(sh.get("head_rows", []))
                    for row_spec in sh["rows"]:
                        r = row_spec["r"]
                        if head_rows and r not in head_rows:
                            continue
                        for col_letters, cell in row_spec["cells"].items():
                            if "v" in cell and isinstance(cell["v"], str) and cell["v"]:
                                ref = f"{col_letters}{r}"
                                self.assertEqual(got["cells"].get(ref, {}).get("text"), cell["v"])

                    # 병합 범위가 정의대로이며, 2행 머리 시트는 머리 행 모든 열을 겹침 없이 덮음
                    self.assertEqual(got["merges"], sh.get("merges", []))
                    if len(head_rows) == 2:
                        r_top, r_bot = min(head_rows), max(head_rows)
                        n_cols = len(sh["cols"])
                        covered = set()
                        for rng in got["merges"]:
                            r1, c1, r2, c2 = parse_range(rng)
                            if r1 < r_top or r2 > r_bot:
                                continue
                            for rr in range(r1, r2 + 1):
                                for cc in range(c1, c2 + 1):
                                    self.assertNotIn((rr, cc), covered, f"머리 병합 겹침: {rng}")
                                    covered.add((rr, cc))
                        for cc in range(1, n_cols + 1):
                            self.assertIn((r_top, cc), covered, f"머리 1행 열 {cc} 병합 누락")

                    # A4 · 방향 · 여백 · 인쇄 영역 · 제목 행 반복
                    self.assertEqual(got["pageSetup"].get("paperSize"), "9")
                    self.assertEqual(got["pageSetup"].get("orientation"), sh["orientation"])
                    self.assertTrue(got["pageMargins"])
                    if sh.get("print_area"):
                        pa = [d for d in parsed["defined"] if d[0] == "_xlnm.Print_Area" and d[1] == idx]
                        self.assertEqual(len(pa), 1, f"{sname} 인쇄 영역 없음")
                    if sh.get("print_titles"):
                        pt = [d for d in parsed["defined"] if d[0] == "_xlnm.Print_Titles" and d[1] == idx]
                        self.assertEqual(len(pt), 1, f"{sname} 제목 행 반복 없음")

    def test_no_hardcoded_unit_prices_or_rates_and_formulas_present(self):
        """숫자 셀은 0 또는 수식만 허용하고, 텍스트에 단가 · 요율 숫자나 금액이 없어야 한다."""
        allowed_num_tok = re.compile(r"^([1-6]\.|[1-9]|1[0-2])$")
        for book in SPEC["books"]:
            parsed = load_xlsx_sheets(SHEETS_DIR / f"{book['key']}.xlsx")
            formula_count = 0
            for sname, sh in parsed["sheets"].items():
                for ref, cell in sh["cells"].items():
                    with self.subTest(book=book["key"], sheet=sname, cell=ref):
                        if "number" in cell:
                            self.assertEqual(float(cell["number"]), 0.0,
                                             f"0 이 아닌 하드코딩 숫자 값 : {cell['number']}")
                        elif "formula" in cell:
                            formula_count += 1
                            self.assertFalse(cell["formula"].startswith("="), "XML 수식 앞에 = 금지")
                        elif "text" in cell:
                            outside = re.sub(r"\[[^\]]*\]", " ", cell["text"])
                            for tok in re.findall(r"\S*\d\S*", outside):
                                self.assertRegex(tok, allowed_num_tok, f"자리 글 밖 숫자 : {tok!r}")
            self.assertGreater(formula_count, 0, f"{book['key']} 에 수식이 하나도 없음")

    def test_deterministic_and_matches_committed_files(self):
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            for d in (d1, d2):
                r = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), "--out", d],
                                   capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            for key in EXPECTED_BOOKS:
                p1 = Path(d1) / f"{key}.xlsx"
                p2 = Path(d2) / f"{key}.xlsx"
                committed = SHEETS_DIR / f"{key}.xlsx"
                with self.subTest(book=key):
                    self.assertEqual(p1.read_bytes(), p2.read_bytes(), "두 번 만들었을 때 바이트가 다름")
                    self.assertEqual(p1.read_bytes(), committed.read_bytes(), "저장된 xlsx 와 바이트가 다름")

    def test_no_forbidden_text_and_docs_point_to_every_sheet(self):
        checks = {**NOT_ALLOWED, **FORBIDDEN_META, **EXTRA_FORBIDDEN}
        for key in EXPECTED_BOOKS:
            parsed = load_xlsx_sheets(SHEETS_DIR / f"{key}.xlsx")
            for label, pat in checks.items():
                with self.subTest(book=key, check=label):
                    self.assertIsNone(re.search(pat, parsed["all_xml"]), f"{label} 이(가) 보임")

        for doc_path in (QC_SKILL / "assets" / "sheets.json", QC_SKILL / "references" / "sheets.md"):
            txt = doc_path.read_text(encoding="utf-8")
            for label, pat in checks.items():
                with self.subTest(file=doc_path.name, check=label):
                    self.assertIsNone(re.search(pat, txt), f"{label} 이(가) 보임")

        ref_doc = (QC_SKILL / "references" / "sheets.md").read_text(encoding="utf-8")
        for key in EXPECTED_BOOKS:
            self.assertIn(f"assets/sheets/{key}.xlsx", ref_doc, key)


if __name__ == "__main__":
    unittest.main()
