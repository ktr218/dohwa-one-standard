"""성과품 본문 서식 한글(HWPX) 틀 8종(dohwa-reporting) 점검. 바깥 패키지 없이 돈다."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_covers import COVERS, EXPECTED_KEYS as COVER_KEYS, FORBIDDEN_META
from tests.test_forms import (
    COMPANY_FONTS,
    FORMS,
    HEADS as FORM_HEADS,
    NOT_ALLOWED,
    SKILL,
    all_text,
    assert_valid_hwpx_structure,
    body_text,
)

DELIVERABLES = SKILL / "assets" / "deliverables"
SPEC = json.loads((SKILL / "assets" / "deliverables.json").read_text(encoding="utf-8"))

GROUPS = {"간지", "설계설명서", "예산서", "목차", "계산서"}
LANDSCAPE = {"divider_h", "spec_desc", "estimate_cover"}
EXPECTED_KEYS = [
    "divider_v",
    "divider_h",
    "spec_desc",
    "estimate_cover",
    "toc_report",
    "toc_qty",
    "calc_hyd",
    "calc_struct",
]

REQUIRED_TEXTS = {
    "divider_v": ["제 [N] 장", "[장 이름]", "[N].1", "[절 제목 1]", "[N].4", "[절 제목 4]"],
    "divider_h": ["[공종]"],
    "spec_desc": [
        "1.0  설 계 설 명 서", "공 사 명", "위    치", "공사목적", "공사기간", "공사개요",
        "공 종", "주 요 시 설 물", "설계기준", "설계변경 조건",
        "예 정 공 정 표", "공사기간(개월)", "12", "비 고",
    ],
    "estimate_cover": [
        "설 계 자", "심 사 자", "담 당", "팀 장", "과 장",
        "설   계   예   산   서", "공 사 명", "위    치", "공사개요",
        "총 공 사 비", "도 급 액", "관 급 자 재 대", "[금액 한글]", "[금액]",
    ],
    "toc_report": ["목     차", "제 1 장", "1.1", "1-1", "제 2 장", "2-1", "제 3 장", "3-2"],
    "toc_qty": ["목     차", "Ⅰ. [대공종 1]", "1. [중공종 1]", "1.1 [세부 공종 1]", "Ⅱ. [대공종 2]"],
    "calc_hyd": [
        "수 리 계 산 서", "1. 설계기준", "2. 계산 조건", "항 목", "적 용 기 준",
        "3. 공급(배제) 계통도", "[공급(배제) 계통도 삽입 자리]",
        "4. 관망해석 결과 요약", "평균수압", "수압분포비율(%)", "검토내용",
    ],
    "calc_struct": [
        "구 조 계 산 서", "1. 목차", "2. 설계기준 및 재료강도", "설 계 기 준",
        "3. 자중 및 연직하중 산출 근거", "산 출 근 거", "체 적(㎥)", "단위중량(kN/㎥)", "중 량(kN)", "[0.000]",
    ],
}

EXTRA_FORBIDDEN = {
    "상용 프로그램 이름": r"\b(?:STmate|EMS|MIDAS|EPANET)\b",
}


class Deliverables(unittest.TestCase):
    def test_all_8_deliverables_exist_and_match_spec(self):
        items = SPEC["deliverables"]
        keys = [d["key"] for d in items]
        self.assertEqual(len(keys), 8)
        self.assertEqual(keys, EXPECTED_KEYS)
        self.assertEqual({p.stem for p in DELIVERABLES.glob("*.hwpx")}, set(EXPECTED_KEYS))
        for d in items:
            with self.subTest(deliverable=d["key"]):
                for field in ("key", "name", "group", "paper", "when"):
                    self.assertTrue(d.get(field), f"{field} 없음")
                self.assertIn(d["group"], GROUPS)
                self.assertEqual(d["paper"], "A4")
                self.assertEqual(d["landscape"], d["key"] in LANDSCAPE)

    def test_each_deliverable_has_valid_hwpx_structure(self):
        for key in EXPECTED_KEYS:
            with self.subTest(deliverable=key):
                assert_valid_hwpx_structure(self, DELIVERABLES / f"{key}.hwpx", allowed_fonts=COMPANY_FONTS)

    def test_paper_size_orientation_and_fonts(self):
        for key in EXPECTED_KEYS:
            with self.subTest(deliverable=key):
                x = all_text(DELIVERABLES / f"{key}.hwpx")
                self.assertIn('width="59528" height="84188"', x, "A4 가 아님")
                want = "NARROWLY" if key in LANDSCAPE else "WIDELY"
                self.assertEqual(re.findall(r'<hp:pagePr landscape="(\w+)"', x), [want])
                fonts = set(re.findall(r'face="([^"]+)"', x))
                self.assertTrue(fonts <= COMPANY_FONTS, f"허용 글꼴 밖 : {fonts - COMPANY_FONTS}")

    def test_required_heads_and_special_features(self):
        for key, needles in REQUIRED_TEXTS.items():
            text = body_text(DELIVERABLES / f"{key}.hwpx")
            for n in needles:
                with self.subTest(deliverable=key, needle=n):
                    self.assertIn(n, text)

        # toc_report : 점선 이끌기 탭 + 로마 소문자 쪽 번호
        toc_r = all_text(DELIVERABLES / "toc_report.hwpx")
        self.assertIn('leader="DOT"', toc_r)
        self.assertIn("<hp:tab ", toc_r)
        self.assertIn('formatType="ROMAN_SMALL"', toc_r)

        # toc_qty · divider_v · divider_h · estimate_cover : 쪽 번호 없음
        for key in ("toc_qty", "divider_v", "divider_h", "estimate_cover"):
            with self.subTest(no_pagenum=key):
                self.assertNotIn("<hp:pageNum", all_text(DELIVERABLES / f"{key}.hwpx"))

        # spec_desc : 마지막 쪽 예정공정표 쪽 나눔 있음
        self.assertIn('pageBreak="1"', all_text(DELIVERABLES / "spec_desc.hwpx"))

    def test_nothing_private_forbidden_or_real_values(self):
        # 장 · 절 · 항 · 목차 쪽번호 · 12개월 열 머리 · 소수 3자리 안내만 허용
        allowed_num = re.compile(r"^(\.?\d+(?:\.\d+)*\.?|\d+\)|\d+-\d+|3자리\()$")
        checks = {**NOT_ALLOWED, **FORBIDDEN_META, **EXTRA_FORBIDDEN}
        for key in EXPECTED_KEYS:
            x = all_text(DELIVERABLES / f"{key}.hwpx")
            for label, pat in checks.items():
                with self.subTest(deliverable=key, check=label):
                    self.assertIsNone(re.search(pat, x), f"{label} 이(가) 보임")
            outside = re.sub(r"\[[^\]]*\]", " ", body_text(DELIVERABLES / f"{key}.hwpx"))
            for tok in re.findall(r"\S*\d\S*", outside):
                with self.subTest(deliverable=key, token=tok):
                    self.assertRegex(tok, allowed_num, "대괄호 밖에 값이 있음")

        for doc_path in (SKILL / "assets" / "deliverables.json", SKILL / "references" / "deliverables.md"):
            txt = doc_path.read_text(encoding="utf-8")
            for label, pat in checks.items():
                with self.subTest(file=doc_path.name, check=label):
                    self.assertIsNone(re.search(pat, txt), f"{label} 이(가) 보임")

    def test_deterministic_and_committed_deliverables_match_script(self):
        script = str(SKILL / "scripts" / "make_forms.py")
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            for d in (d1, d2):
                r = subprocess.run([sys.executable, "-X", "utf8", script, "--deliverables", "--out", d],
                                   capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            for key in EXPECTED_KEYS:
                p1 = Path(d1) / f"{key}.hwpx"
                p2 = Path(d2) / f"{key}.hwpx"
                committed = DELIVERABLES / f"{key}.hwpx"
                with self.subTest(deliverable=key):
                    self.assertEqual(p1.read_bytes(), p2.read_bytes(), "두 번 만들었을 때 바이트가 다름")
                    self.assertEqual(p1.read_bytes(), committed.read_bytes(), "저장된 파일과 바이트가 다름")

    def test_existing_37_hwpx_unchanged_by_script(self):
        script = str(SKILL / "scripts" / "make_forms.py")
        with tempfile.TemporaryDirectory() as df, tempfile.TemporaryDirectory() as dc:
            r1 = subprocess.run([sys.executable, "-X", "utf8", script, "--out", df],
                                capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
            r2 = subprocess.run([sys.executable, "-X", "utf8", script, "--covers", "--out", dc],
                                capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
            for key in FORM_HEADS:
                with self.subTest(form=key):
                    self.assertEqual((Path(df) / f"{key}.hwpx").read_bytes(), (FORMS / f"{key}.hwpx").read_bytes())
            for key in COVER_KEYS:
                with self.subTest(cover=key):
                    self.assertEqual((Path(dc) / f"{key}.hwpx").read_bytes(), (COVERS / f"{key}.hwpx").read_bytes())

    def test_docs_point_to_every_deliverable(self):
        doc = (SKILL / "references" / "deliverables.md").read_text(encoding="utf-8")
        for key in EXPECTED_KEYS:
            self.assertIn(f"assets/deliverables/{key}.hwpx", doc, key)


if __name__ == "__main__":
    unittest.main()
