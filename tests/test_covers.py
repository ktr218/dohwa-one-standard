"""표지 한글(HWPX) 틀 13종(dohwa-reporting) 점검. 바깥 패키지 없이 돈다."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from tests.test_forms import (
    COMPANY_FONTS,
    FORMS,
    HEADS as FORM_HEADS,
    NOT_ALLOWED,
    NS,
    ROOT,
    SKILL,
    all_text,
    assert_valid_hwpx_structure,
    body_text,
)

COVERS = SKILL / "assets" / "covers"
SPEC = json.loads((SKILL / "assets" / "covers.json").read_text(encoding="utf-8"))

COVER_FONTS = COMPANY_FONTS | {"HY울릉도M"}
GROUPS = {"세로", "가로", "도면", "책등", "라벨", "CD"}
A3_COVERS = {"cover_d1", "cover_d2"}
LANDSCAPE = {"cover_h1", "cover_h2", "cover_h3", "cover_d1", "cover_d2", "cd2"}

EXPECTED_KEYS = [
    "cover_v1", "cover_v2", "cover_v3", "cover_v4",
    "cover_h1", "cover_h2", "cover_h3",
    "cover_d1", "cover_d2",
    "spine", "label", "cd1", "cd2",
]

REQUIRED_TEXTS = {
    "cover_v1": ["[제출 단계]", "[사업명]", "보   고   서", "[연도]. [월].", "[발주처 로고]", "[발주처]"],
    "cover_v2": ["[사업명]", "보   고   서", "- [부제] -", "[연도]. [월].", "[발주처 로고]", "[발주처]"],
    "cover_v3": ["관 리", "번 호", "[번호]", "[연도]. [월].", "[사업명]", "보   고   서", "[ 부 록 ]", "[발주처 로고]"],
    "cover_v4": ["[사업명]", "[월] 월 간 공 정 보 고", "[연도]. [월]. [일].", "(주)", "[수행사 1]", "[수행사 2]", "[수행사 3]"],
    "cover_h1": ["[사업명]", "설   계   예   산   서", "([공종])", "[연도]. [월].", "[발주처 로고]", "[발주처]"],
    "cover_h2": ["[사업명]", "설   계   예   산   서", "([공종])", "[연도]. [월].", "[발주처 로고]", "[발주처]"],
    "cover_h3": ["설 계 자", "심 사 자", "담 당", "과 장", "위 치", "공 사 명", "공사개요", "총 공 사 비", "도 급 액", "관 급 자 재 대", "[금액]"],
    "cover_d1": ["[사업명]", "설   계   도   면", "[연도]. [월].", "[발주처 로고]", "[발주처]"],
    "cover_d2": ["[사업명]", "설   계   도   면", "[연도]. [월].", "[발주처 로고]", "[발주처]", "(주)", "[수행사 1]"],
    "spine": ["[사업명]", "보", "고", "서", "([권 번호])", "[발주처]", "15mm", "20mm", "30mm", "40mm"],
    "label": ["[사업명]", "성과품 목록", "[성과품]", "[부수]", "[연도]. [월].", "[발주처 로고]", "바인더 등 라벨"],
    "cd1": ["[사업명]", "[성과품] 전자파일", "[연도]. [월].", "[발주처 로고]", "[발주처]", "120×120mm"],
    "cd2": ["■ 수록 목록", "번호", "수록 내용", "파일 형식", "[수록 내용]", "[파일 형식]", "[성과품] 전자파일", "[발주처 로고]", "6mm"],
}

FORBIDDEN_META = {
    "수집 · 분석 · 표본 · 조사 표현": r"수집|분석|표본|조사|학습",
    "내부 IP": r"\b192\.168\.\d+\.\d+\b",
    "특정 발주처 표기": r"K-water|\bWS\b",
}


class Covers(unittest.TestCase):
    def test_all_13_covers_exist_and_match_spec(self):
        items = SPEC["covers"]
        keys = [c["key"] for c in items]
        self.assertEqual(len(keys), 13)
        self.assertEqual(keys, EXPECTED_KEYS)
        self.assertEqual({p.stem for p in COVERS.glob("*.hwpx")}, set(EXPECTED_KEYS), "표지 폴더 파일이 목록과 다름")
        self.assertFalse((COVERS / "_catalog.hwpx").exists(), "_catalog.hwpx 는 만들지 않음")
        for c in items:
            with self.subTest(cover=c["key"]):
                for field in ("key", "name", "group", "paper", "when"):
                    self.assertTrue(c.get(field), f"{field} 없음")
                self.assertIn(c["group"], GROUPS)
                self.assertIn(c["paper"], {"A4", "A3"})
                self.assertIsInstance(c.get("landscape"), bool)
                self.assertEqual(c["paper"] == "A3", c["key"] in A3_COVERS)
                self.assertEqual(c["landscape"], c["key"] in LANDSCAPE)

    def test_each_cover_has_valid_hwpx_structure(self):
        for key in EXPECTED_KEYS:
            with self.subTest(cover=key):
                assert_valid_hwpx_structure(self, COVERS / f"{key}.hwpx", allowed_fonts=COVER_FONTS)

    def test_paper_size_and_orientation(self):
        for key in EXPECTED_KEYS:
            with self.subTest(cover=key):
                x = all_text(COVERS / f"{key}.hwpx")
                if key in A3_COVERS:
                    self.assertIn('width="84188" height="119055"', x, "A3(297×420mm) 가 아님")
                else:
                    self.assertIn('width="59528" height="84188"', x, "A4 가 아님")
                want = "NARROWLY" if key in LANDSCAPE else "WIDELY"
                self.assertEqual(re.findall(r'<hp:pagePr landscape="(\w+)"', x), [want])

    def test_fonts_and_common_cover_rules(self):
        for key in EXPECTED_KEYS:
            with self.subTest(cover=key):
                x = all_text(COVERS / f"{key}.hwpx")
                fonts = set(re.findall(r'face="([^"]+)"', x))
                self.assertTrue(fonts <= COVER_FONTS, f"허용 글꼴 밖 : {fonts - COVER_FONTS}")
                self.assertNotIn("<hp:pageNum", x, "표지에 쪽 번호가 있음")
                self.assertNotIn('horizontal="DISTRIBUTE"', x, "배분 정렬 금지")
                self.assertNotIn("gradation", x, "그라데이션 금지")

    def test_required_texts_and_layout_markers(self):
        for key, needles in REQUIRED_TEXTS.items():
            text = body_text(COVERS / f"{key}.hwpx")
            for n in needles:
                with self.subTest(cover=key, needle=n):
                    self.assertIn(n, text)
        # 특징적인 선 · 색 · 방향 확인
        self.assertIn("#7F7F7F", all_text(COVERS / "cover_v2.hwpx"))
        v3 = all_text(COVERS / "cover_v3.hwpx")
        self.assertIn('type="BOTTOM"', v3)
        self.assertIn("DOUBLE_SLIM", v3)
        self.assertIn("#1F3864", all_text(COVERS / "cover_v4.hwpx"))
        self.assertIn('width="1.5 mm"', all_text(COVERS / "cover_h2.hwpx"))
        self.assertIn("DOUBLE_SLIM", all_text(COVERS / "cover_d2.hwpx"))

    def test_vertical_cells_match_spec_individually(self):
        """정의(covers.json)에서 세로여야 할 칸(spine · label · cd2)을 뽑아 각 칸이 VERTICALALL 인지 확인."""
        checked_covers = set()
        for cover in SPEC["covers"]:
            key = cover["key"]
            expected = []
            tbl_idx = 0
            for item in cover["body"]:
                if isinstance(item, dict) and "grid_box" in item:
                    for cell in item["grid_box"].get("cells", []):
                        if cell.get("dir") == "VERTICALALL":
                            expected.append((tbl_idx, cell["r"], cell["c"]))
                    tbl_idx += 1
            if not expected:
                continue
            checked_covers.add(key)
            with zipfile.ZipFile(COVERS / f"{key}.hwpx") as z:
                sec = ET.fromstring(z.read("Contents/section0.xml").decode("utf-8"))
            tbls = sec.findall(".//hp:tbl", NS)
            for ti, r, c in expected:
                with self.subTest(cover=key, table=ti, row=r, col=c):
                    self.assertLess(ti, len(tbls), f"{key} 표 {ti} 없음")
                    found = None
                    for tc in tbls[ti].findall("./hp:tr/hp:tc", NS):
                        addr = tc.find("hp:cellAddr", NS)
                        if int(addr.attrib["rowAddr"]) == r and int(addr.attrib["colAddr"]) == c:
                            found = tc
                            break
                    self.assertIsNotNone(found, f"{key} 표 {ti} ({r},{c}) 칸 없음")
                    sub = found.find("hp:subList", NS)
                    self.assertEqual(sub.attrib.get("textDirection"), "VERTICALALL",
                                     f"{key} 표 {ti} ({r},{c}) textDirection != VERTICALALL")
        self.assertEqual(checked_covers, {"spine", "label", "cd2"})

    def test_nothing_private_forbidden_or_real_values(self):
        allowed_num = re.compile(r"^([1-5]|\(?\d+mm\)?|\(?\d+×\d+mm\)?)$")
        for key in EXPECTED_KEYS:
            x = all_text(COVERS / f"{key}.hwpx")
            for label, pat in {**NOT_ALLOWED, **FORBIDDEN_META}.items():
                with self.subTest(cover=key, check=label):
                    self.assertIsNone(re.search(pat, x), f"{label} 이(가) 보임")
            outside = re.sub(r"\[[^\]]*\]", " ", body_text(COVERS / f"{key}.hwpx"))
            for tok in re.findall(r"\S*\d\S*", outside):
                with self.subTest(cover=key, token=tok):
                    self.assertRegex(tok, allowed_num, "대괄호 밖에 값이 있음")

        for doc_path in (SKILL / "assets" / "covers.json", SKILL / "references" / "covers.md"):
            txt = doc_path.read_text(encoding="utf-8")
            for label, pat in {**NOT_ALLOWED, **FORBIDDEN_META}.items():
                with self.subTest(file=doc_path.name, check=label):
                    self.assertIsNone(re.search(pat, txt), f"{label} 이(가) 보임")

    def test_deterministic_and_committed_covers_match_script(self):
        script = str(SKILL / "scripts" / "make_forms.py")
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            for d in (d1, d2):
                r = subprocess.run([sys.executable, "-X", "utf8", script, "--covers", "--out", d],
                                   capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            for key in EXPECTED_KEYS:
                p1, p2, committed = Path(d1) / f"{key}.hwpx", Path(d2) / f"{key}.hwpx", COVERS / f"{key}.hwpx"
                with self.subTest(cover=key):
                    self.assertEqual(p1.read_bytes(), p2.read_bytes(), "두 번 만들었을 때 바이트가 다름")
                    self.assertEqual(p1.read_bytes(), committed.read_bytes(), "저장된 표지 파일과 바이트가 다름")

    def test_existing_24_forms_unchanged_by_script(self):
        script = str(SKILL / "scripts" / "make_forms.py")
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, "-X", "utf8", script, "--out", d],
                               capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            for key in FORM_HEADS:
                with self.subTest(form=key):
                    self.assertEqual((Path(d) / f"{key}.hwpx").read_bytes(),
                                     (FORMS / f"{key}.hwpx").read_bytes(),
                                     f"기존 틀 {key}.hwpx 바이트가 바뀜")

    def test_docs_point_to_every_cover(self):
        doc = (SKILL / "references" / "covers.md").read_text(encoding="utf-8")
        for key in EXPECTED_KEYS:
            self.assertIn(f"assets/covers/{key}.hwpx", doc, key)


if __name__ == "__main__":
    unittest.main()
