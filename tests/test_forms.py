"""보고자료 한글(HWPX) 틀(dohwa-reporting) 점검. 바깥 패키지 없이 돈다."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "dohwa-reporting"
FORMS = SKILL / "assets" / "forms"
SPEC = json.loads((SKILL / "assets" / "forms.json").read_text(encoding="utf-8"))

# 틀마다 반드시 있어야 하는 머리(회사 보고자료 양식의 큰 제목 순서)
HEADS = {
    "brief": ["(검토배경)", "현  황", "문제점 및 검토내용", "향후 추진계획"],
    "summary": ["사 업 개 요", "사업개요", "위치도 및 시설현황", "사업내용", "사업비", "사업효과 및 향후계획"],
    "progress": ["공 정 보 고", "과업개요", "공정현황", "전월누계", "금월실적", "세부공정표", "금월 추진 및 익월 예정",
                 "공정부진 사유 및 만회대책", "감독관 지시 · 협의사항 처리결과"],
    "review": ["검토 배경 및 목적", "검토 조건", "검토 내용", "검토 결과", "결론 및 건의"],
    "action": ["검 토 의 견  조 치 결 과 서", "[발주처]", "□ 검토의견 조치결과", "구 분", "검토의견", "조치결과",
               "반영여부", "반영", "미반영", "비 고"],
    "minutes": ["회     의     록", "□ 과 업 명", "□ 일    시", "□ 장    소", "□ 세부내용", "구 분", "회 의 내 용",
                "참 석 자", "회의 내용"],
    "consult": ["협의 배경 및 목적", "현  황", "협의 요청 사항", "근거 법령", "검토 방안", "붙임"],
}
COMPANY_FONTS = {"HY헤드라인M", "휴먼명조", "한양중고딕", "맑은 고딕"}
LANDSCAPE = {"action"}  # 조치계획(결과)서만 A4 가로

NOT_ALLOWED = {
    "개인 폴더 경로": r"[A-Za-z]:[\\/]+Users[\\/]",
    "메일 주소": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    "전화번호 꼴": r"\b0\d{1,2}-\d{3,4}-\d{4}\b",
    "회사 표기": r"㈜|주식회사",
    "마크다운 굵게 · 제목": r"\*\*|###",
    "이모지": "[\U0001F300-\U0001FAFF☀-⛿✀-➿]",
}


def body_text(path):
    """section0.xml 의 글(hp:t)만 이어 붙인다."""
    with zipfile.ZipFile(path) as z:
        xml = z.read("Contents/section0.xml").decode("utf-8")
    return " ".join(re.findall(r"<hp:t>([^<]*)</hp:t>", xml))


def all_text(path):
    with zipfile.ZipFile(path) as z:
        return " ".join(z.read(n).decode("utf-8", "replace") for n in z.namelist())


class Forms(unittest.TestCase):
    def test_seven_forms_exist_and_match_spec(self):
        keys = [f["key"] for f in SPEC["forms"]]
        self.assertEqual(sorted(keys), sorted(HEADS))
        self.assertEqual({p.stem for p in FORMS.glob("*.hwpx")}, set(HEADS), "틀 폴더의 파일이 목록과 다름")

    def test_each_is_a_hwpx_package(self):
        for key in HEADS:
            with self.subTest(form=key):
                with zipfile.ZipFile(FORMS / f"{key}.hwpx") as z:
                    self.assertIsNone(z.testzip())
                    first = z.infolist()[0]
                    self.assertEqual(first.filename, "mimetype", "mimetype 이 맨 앞이 아님")
                    self.assertEqual(first.compress_type, zipfile.ZIP_STORED, "mimetype 은 압축하지 않음")
                    self.assertEqual(z.read("mimetype"), b"application/hwp+zip")
                    for n in ("Contents/header.xml", "Contents/section0.xml", "Contents/content.hpf",
                              "META-INF/container.xml", "version.xml"):
                        self.assertIn(n, z.namelist())

    def test_heads_are_in_the_text(self):
        for key, heads in HEADS.items():
            text = body_text(FORMS / f"{key}.hwpx")
            for h in heads:
                with self.subTest(form=key, head=h):
                    self.assertIn(h, text)

    def test_page_and_font(self):
        for key in HEADS:
            with self.subTest(form=key):
                x = all_text(FORMS / f"{key}.hwpx")
                self.assertIn('width="59528" height="84188"', x, "A4 가 아님")
                fonts = set(re.findall(r'face="([^"]+)"', x))
                self.assertTrue(fonts <= COMPANY_FONTS, f"회사 글꼴 밖 : {fonts - COMPANY_FONTS}")
                colors = set(re.findall(r'textColor="(#[0-9A-Fa-f]{6})"', x))
                self.assertTrue(colors <= {"#000000", "#FFFFFF"}, f"글자 색 : {colors}")

    def test_orientation(self):
        """조치계획(결과)서만 가로(NARROWLY), 나머지는 세로(WIDELY)"""
        for key in HEADS:
            with self.subTest(form=key):
                x = all_text(FORMS / f"{key}.hwpx")
                want = "NARROWLY" if key in LANDSCAPE else "WIDELY"
                self.assertEqual(re.findall(r'<hp:pagePr landscape="(\w+)"', x), [want])

    def test_common_frame(self):
        """공통 틀 : 쪽 번호 「- 1 -」 아래 가운데, 표 머리 회색, 열린 표(맨 왼쪽 세로선 없음)"""
        for key in HEADS:
            with self.subTest(form=key):
                x = all_text(FORMS / f"{key}.hwpx")
                if key == "minutes":
                    self.assertNotIn("<hp:pageNum", x)
                else:
                    self.assertIn('<hp:pageNum pos="BOTTOM_CENTER" formatType="DIGIT" sideChar="-"/>', x)
                if key != "minutes":
                    self.assertIn('faceColor="#D6D6D6"', x, "표 머리 회색 없음")
                if key not in ("minutes", "action"):
                    self.assertIn('faceColor="#000066"', x, "큰 제목 막대 없음")
                    self.assertIn('<hh:leftBorder type="NONE" width="0.12 mm" color="#000000"/>'
                                  '<hh:rightBorder type="SOLID" width="0.12 mm" color="#000000"/>'
                                  '<hh:topBorder type="SOLID" width="0.4 mm" color="#000000"/>', x, "열린 표 아님")

    def test_nothing_private_or_decorative(self):
        for key in HEADS:
            x = all_text(FORMS / f"{key}.hwpx")
            for label, pat in NOT_ALLOWED.items():
                with self.subTest(form=key, check=label):
                    self.assertIsNone(re.search(pat, x), f"{label} 이(가) 보임")

    def test_body_is_placeholders_only(self):
        """채울 곳은 대괄호 자리 글이어야 한다. 대괄호 밖에 숫자가 들어간 줄(실제 값)이 없는지 본다."""
        allowed = re.compile(r"^\d(안|\.|부\.)?$")  # 번호 · 1안 · 붙임 1. · 1부.
        for key in HEADS:
            outside = re.sub(r"\[[^\]]*\]", " ", body_text(FORMS / f"{key}.hwpx"))
            for tok in re.findall(r"\S*\d\S*", outside):
                with self.subTest(form=key, token=tok):
                    self.assertRegex(tok, allowed, "대괄호 밖에 값이 있음")

    def test_committed_forms_are_what_the_script_makes(self):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, "-X", "utf8", str(SKILL / "scripts" / "make_forms.py"), "--out", d],
                               capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            for key in HEADS:
                new, old = Path(d) / f"{key}.hwpx", FORMS / f"{key}.hwpx"
                with self.subTest(form=key):
                    with zipfile.ZipFile(new) as a, zipfile.ZipFile(old) as b:
                        self.assertEqual(a.namelist(), b.namelist())
                        for n in a.namelist():
                            self.assertEqual(a.read(n), b.read(n), f"{n} → make_forms.py 로 다시 만들 것")
                    self.assertEqual(new.read_bytes(), old.read_bytes(), "zip 바이트가 다름")

    def test_docs_point_to_every_form(self):
        doc = (SKILL / "references" / "report-forms.md").read_text(encoding="utf-8")
        for key in HEADS:
            self.assertIn(f"assets/forms/{key}.hwpx", doc, key)


if __name__ == "__main__":
    unittest.main()
