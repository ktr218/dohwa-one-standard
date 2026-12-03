"""장표 스킬(dohwa-ppt) 점검.

앞의 세 가지는 바깥 패키지 없이 돈다. 만들기 시험은 python-pptx 가 있을 때만 돈다.
"""
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "dohwa-ppt"
TYPES = json.loads((SKILL / "assets" / "deck_types.json").read_text(encoding="utf-8"))
TEMPLATES = SKILL / "assets" / "templates"
HAS_PPTX = importlib.util.find_spec("pptx") is not None


def slide_count(path):
    with zipfile.ZipFile(path) as z:
        return sum(1 for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n))


def all_text(path):
    with zipfile.ZipFile(path) as z:
        return " ".join(z.read(n).decode("utf-8", "ignore") for n in z.namelist() if n.endswith(".xml"))


def expected_slides(chapters, style):
    """표지 + 목차 + 본문 + 간지. 간지는 간지를 쓰는 스타일에서 본문이 2장 이상인 장에만. "only" 가 다른 스타일인 장표는 뺀다."""
    n = 2
    for c in chapters:
        k = sum(1 for s in c["slides"] if s.get("only", style) == style)
        n += k + (1 if TYPES["styles"][style]["divider"] and k >= 2 else 0)
    return n


class Templates(unittest.TestCase):
    def test_every_type_and_style_has_a_template(self):
        for t in TYPES["types"]:
            for style in TYPES["styles"]:
                p = TEMPLATES / f"{t['key']}_{style}.pptx"
                self.assertTrue(p.exists(), f"템플릿 없음 : {p.name}")
                self.assertEqual(slide_count(p), expected_slides(t["chapters"], style), f"{p.name} 장 수")

    def test_every_template_is_a4_landscape(self):
        """출력해서 쓰므로 두 스타일 모두 A4 가로(27.5×19.05cm)."""
        for p in TEMPLATES.glob("*.pptx"):
            with zipfile.ZipFile(p) as z:
                m = re.search(rb'<p:sldSz cx="(\d+)" cy="(\d+)"', z.read("ppt/presentation.xml"))
            self.assertEqual((int(m.group(1)), int(m.group(2))), (9906000, 6858000), p.name)
        for meta in TYPES["styles"].values():
            self.assertIn("A4", meta["size"])

    def test_text_stays_inside_print_margin(self):
        """글이 든 도형은 쪽 가장자리 5mm(프린터가 못 찍는 곳) 안으로 들어가지 않는다. 띠 · 선 같은 꾸밈은 상관없다."""
        W, H, M = 9906000, 6858000, 180000  # 5mm = 180000 EMU
        sp_re = re.compile(rb"<p:sp>.*?</p:sp>", re.S)
        for p in TEMPLATES.glob("*.pptx"):
            with zipfile.ZipFile(p) as z:
                for n in z.namelist():
                    if not re.match(r"ppt/(slides/slide|slideLayouts/slideLayout)\d+\.xml$", n):
                        continue
                    for sp in sp_re.findall(z.read(n)):
                        if b"<a:t>" not in sp or b"<p:ph" in sp:
                            continue
                        off = re.search(rb'<a:off x="(-?\d+)" y="(-?\d+)"/><a:ext cx="(\d+)" cy="(\d+)"', sp)
                        if not off:
                            continue
                        x, y, w, h = map(int, off.groups())
                        t = b"".join(re.findall(rb"<a:t>([^<]*)</a:t>", sp)).decode("utf-8")[:20]
                        self.assertTrue(x >= M and y >= M and x + w <= W - M and y + h <= H - M,
                                        f"{p.name} {n} 「{t}」 이 5mm 여백 안으로 들어감")

    def test_no_stray_templates(self):
        want = {f"{t['key']}_{s}.pptx" for t in TYPES["types"] for s in TYPES["styles"]}
        want |= {f"patterns_{s}.pptx" for s in TYPES["styles"]}
        self.assertEqual({p.name for p in TEMPLATES.glob("*.pptx")}, want)

    def test_templates_carry_no_author_or_foreign_font(self):
        for p in TEMPLATES.glob("*.pptx"):
            x = all_text(p)
            self.assertNotIn("Steve Canny", x, p.name)
            self.assertIn("DOHWA ONE Standard", x, p.name)
            fonts = set(re.findall(r'<a:(?:latin|ea) typeface="([^"+][^"]*)"', x))
            self.assertLessEqual(fonts, {"맑은 고딕"}, f"{p.name} 글꼴 {fonts}")

    def test_docs_list_every_type(self):
        doc = (SKILL / "references" / "deck-types.md").read_text(encoding="utf-8")
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for t in TYPES["types"]:
            self.assertIn(f"`{t['key']}`", doc, t["key"])
            self.assertIn(f"`{t['key']}`", skill, t["key"])


class CheckDeck(unittest.TestCase):
    def run_check(self, path):
        r = subprocess.run([sys.executable, "-X", "utf8", str(SKILL / "scripts" / "check_deck.py"), str(path), "--json"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return json.loads(r.stdout)

    def test_own_templates_pass_own_check(self):
        for p in sorted(TEMPLATES.glob("*.pptx")):
            out = self.run_check(p)
            self.assertEqual(out["findings"], [], f"{p.name} : {out['findings']}")

    # ---- 시험용 pptx : 자기 템플릿을 zip 째로 고쳐 만든다(python-pptx 없이) ----
    BASE = TEMPLATES / "kickoff_form.pptx"
    NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
          'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')

    @staticmethod
    def sp(text, extra=""):
        return ('<p:sp><p:nvSpPr><p:cNvPr id="990" name="t"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>%s</p:spPr>'
                '<p:txBody><a:bodyPr/><a:p><a:r><a:rPr lang="ko-KR" sz="1200"/><a:t>%s</a:t></a:r></a:p></p:txBody></p:sp>'
                % (extra, text))

    def rewrite(self, d, edits=None, extra=None):
        out = Path(d) / "t.pptx"
        with zipfile.ZipFile(self.BASE) as a, zipfile.ZipFile(out, "w") as b:
            for n in a.namelist():
                x = a.read(n)
                if edits and n in edits:
                    x = edits[n](x.decode("utf-8")).encode("utf-8")
                b.writestr(n, x)
            for n, x in (extra or {}).items():
                b.writestr(n, x)
        return out

    def add_shape(self, text, extra=""):
        return lambda x: x.replace("</p:spTree>", self.sp(text, extra) + "</p:spTree>", 1)

    def items(self, out):
        return [f["item"] for f in out["findings"]]

    def test_second_master_and_foreign_master_text_are_reported(self):
        with tempfile.TemporaryDirectory() as d:
            with zipfile.ZipFile(self.BASE) as z:
                m1 = z.read("ppt/slideMasters/slideMaster1.xml")
            p = self.rewrite(d, edits={"ppt/slideLayouts/slideLayout6.xml": lambda x: x.replace("[과업명]", "○○지구 옛 정비사업")},
                             extra={"ppt/slideMasters/slideMaster2.xml": m1})
            out = self.run_check(p)
            self.assertIn("마스터", self.items(out))
            self.assertIn("마스터에 남은 글", self.items(out))
            self.assertEqual(out["masters"], 2)
            self.assertTrue(any("○○지구 옛 정비사업" in f["text"] for f in out["findings"]))

    def test_tiny_text_in_layout_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.rewrite(d, edits={"ppt/slideLayouts/slideLayout6.xml": lambda x: re.sub(r'sz="\d+"', 'sz="700"', x)})
            out = self.run_check(p)
            self.assertTrue(any("마스터 · 배치에 9pt 미만" in f["text"] for f in out["findings"]), out["findings"])

    def test_gradient_on_many_slides_is_reported(self):
        names = ["ppt/slides/slide%d.xml" % i for i in range(1, 15)]
        grad = self.add_shape("", "<a:gradFill><a:gsLst/></a:gradFill>")
        with tempfile.TemporaryDirectory() as d:
            out = self.run_check(self.rewrite(d, edits={n: grad for n in names[:3]}))
            self.assertFalse(any("그라데이션" in f["text"] for f in out["findings"]), "14장 중 3장은 지적하지 않음")
        with tempfile.TemporaryDirectory() as d:
            out = self.run_check(self.rewrite(d, edits={n: grad for n in names[:6]}))
            self.assertTrue(any("그라데이션" in f["text"] for f in out["findings"]), out["findings"])

    def test_greeting_only_last_slide_is_reported(self):
        last = "<p:sld %s><p:cSld><p:spTree>%s</p:spTree></p:cSld></p:sld>" % (self.NS, self.sp("감사합니다!"))
        with tempfile.TemporaryDirectory() as d:
            out = self.run_check(self.rewrite(d, extra=None, edits={"ppt/slides/slide14.xml": lambda x: last}))
            self.assertIn("끝 장", self.items(out))

    def test_screen_sizes_are_told_to_go_a4(self):
        for cx, cy in ((12192000, 6858000), (9144000, 6858000)):
            fix = lambda x, cx=cx, cy=cy: re.sub(r'<p:sldSz cx="\d+" cy="\d+"', '<p:sldSz cx="%d" cy="%d"' % (cx, cy), x)  # noqa: E731
            with tempfile.TemporaryDirectory() as d:
                out = self.run_check(self.rewrite(d, edits={"ppt/presentation.xml": fix}))
                self.assertTrue(any(f["item"] == "크기" and "A4" in f["text"] for f in out["findings"]), out["findings"])

    def test_todo_marks_are_counted_per_slide(self):
        with tempfile.TemporaryDirectory() as d:
            two = lambda x: self.add_shape("[확인 필요] 위치도")(self.add_shape("[확인 필요] 과업명")(x))  # noqa: E731
            p = self.rewrite(d, edits={"ppt/slides/slide3.xml": two, "ppt/slides/slide5.xml": self.add_shape("[확인 필요]")})
            out = self.run_check(p)
            self.assertEqual(out["todo"], {"total": 3, "slides": {"3": 2, "5": 1}})
            self.assertNotIn("[확인 필요]", " ".join(self.items(out)), "정보이지 지적이 아님")
            r = subprocess.run([sys.executable, "-X", "utf8", str(SKILL / "scripts" / "check_deck.py"), str(p)],
                               capture_output=True, text=True, encoding="utf-8")
            self.assertIn("[확인 필요] 3곳 (3장 2 · 5장 1)", r.stdout)

    def test_bad_file_is_reported_not_crashed(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.pptx"
            bad.write_bytes(b"not a zip")
            r = subprocess.run([sys.executable, "-X", "utf8", str(SKILL / "scripts" / "check_deck.py"), str(bad)],
                               capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 1)
            self.assertIn("열 수 없음", r.stdout)


@unittest.skipUnless(HAS_PPTX, "python-pptx 가 없어 만들기 시험을 건너뜀")
class MakeDeck(unittest.TestCase):
    def make(self, *args):
        return subprocess.run([sys.executable, "-X", "utf8", str(SKILL / "scripts" / "make_deck.py"), *args],
                              capture_output=True, text=True, encoding="utf-8")

    def test_example_spec_builds_in_both_styles(self):
        spec = json.loads((SKILL / "assets" / "example_spec.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as d:
            for style in TYPES["styles"]:
                out = Path(d) / f"ex_{style}.pptx"
                r = self.make("--spec", str(SKILL / "assets" / "example_spec.json"), "--style", style, "--out", str(out))
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertEqual(slide_count(out), expected_slides(spec["chapters"], style))
                self.assertIn("12.4", all_text(out))

    def test_committed_templates_are_what_the_script_makes(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.make("--all", d)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            for p in sorted(Path(d).glob("*.pptx")):
                with zipfile.ZipFile(p) as a, zipfile.ZipFile(TEMPLATES / p.name) as b:
                    self.assertEqual(sorted(a.namelist()), sorted(b.namelist()), p.name)
                    for n in a.namelist():
                        self.assertEqual(a.read(n), b.read(n), f"{p.name} 안 {n} → make_deck.py --all 로 다시 만들 것")

    def build(self, d, spec, style):
        f = Path(d) / "s.json"
        f.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        out = Path(d) / ("o_%s.pptx" % style)
        r = self.make("--spec", str(f), "--style", style, "--out", str(out))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return out, r.stdout

    def test_note_sits_right_under_table(self):
        from pptx import Presentation
        table = {"type": "table", "head": ["구분", "가", "나"], "rows": [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"]]}
        spec = {"title": "과업명", "kind": "보고", "chapters": [{"title": "장", "slides": [{
            "title": "표", "lead": "요지", "cols": [[{"type": "head", "text": "소제목"}, table, {"type": "note", "text": "※ 주석"}]]}]}]}
        with tempfile.TemporaryDirectory() as d:
            for style in TYPES["styles"]:
                out, _ = self.build(d, spec, style)
                prs = Presentation(str(out))
                sl = prs.slides[-1]
                tb = [s for s in sl.shapes if s.has_table][0]
                note = [s for s in sl.shapes if s.has_text_frame and s.text_frame.text == "※ 주석"][0]
                gap = (note.top - (tb.top + tb.height)) / prs.slide_height
                self.assertGreaterEqual(gap, 0, f"{style} 주석이 표와 겹침")
                self.assertLess(gap, 0.03, f"{style} 주석이 표에서 떨어짐({gap:.3f})")

    def test_settings_are_not_counted_as_text(self):
        rows = [["가나다라마바사", "가나다라마바사", "가나다라마바사", "가나다라마바사", "가나다라마바사"] for _ in range(5)]
        table = {"type": "table", "head": ["구분", "가", "나", "다", "라"], "rows": rows,
                 "widths": [2.25, 3.5, 3.5, 3.5, 1.75], "align": ["c", "l", "l", "l", "c"], "hi_col": 2}
        spec = {"title": "과업명", "kind": "보고", "chapters": [{"title": "장", "slides": [{"title": "표", "cols": [[table]]}]}]}
        self.assertGreater(len(json.dumps(table, ensure_ascii=False)), 260 * 1.25 + 30, "시험 전제 : 설정까지 세면 넘침")
        with tempfile.TemporaryDirectory() as d:
            _, out = self.build(d, spec, "design")
            self.assertNotIn("글이 많다", out)

    def test_only_key_picks_slides_per_style(self):
        sd = lambda t, **k: dict({"title": t, "cols": [[{"type": "bullets", "items": [t + " 본문"]}]]}, **k)  # noqa: E731
        spec = {"title": "과업명", "kind": "보고", "chapters": [
            {"title": "첫 장", "slides": [sd("인쇄전용표", only="form"), sd("발표전용표", only="design"), sd("공통표")]},
            {"title": "둘째 장", "slides": [sd("발표만", only="design")]}]}
        with tempfile.TemporaryDirectory() as d:
            for style, mine, other in (("form", "인쇄전용표", "발표전용표"), ("design", "발표전용표", "인쇄전용표")):
                out, _ = self.build(d, spec, style)
                x = all_text(out)
                self.assertIn(mine, x)
                self.assertNotIn(other, x)
                self.assertIn("공통표", x)
                self.assertEqual(slide_count(out), expected_slides(spec["chapters"], style), style)
            self.assertNotIn("둘째 장", all_text(Path(d) / "o_form.pptx"), "장표가 없는 장은 빠짐")

    def test_single_slide_chapter_has_no_divider(self):
        sd = lambda t: {"title": t, "cols": [[{"type": "bullets", "items": ["본문"]}]]}  # noqa: E731
        spec = {"title": "과업명", "kind": "보고", "chapters": [
            {"title": "한장짜리", "slides": [sd("가")]}, {"title": "두장짜리", "slides": [sd("나"), sd("다")]}]}
        with tempfile.TemporaryDirectory() as d:
            out, _ = self.build(d, spec, "design")
            self.assertEqual(slide_count(out), 2 + 3 + 1)
            with zipfile.ZipFile(out) as z:
                lay = {i: re.search(r"slideLayout(\d+)\.xml", z.read("ppt/slides/_rels/slide%d.xml.rels" % i).decode()).group(1)
                       for i in range(3, 7)}
                s4 = z.read("ppt/slides/slide4.xml").decode("utf-8")
            body, plain = lay[3], lay[4]
            self.assertNotEqual(body, plain, "3장 = 한장짜리 본문(간지 없음), 4장 = 두장짜리 간지")
            self.assertIn("두장짜리", s4)
            self.assertEqual([lay[5], lay[6]], [body, body])
            out, _ = self.build(d, spec, "form")
            self.assertEqual(slide_count(out), 2 + 3)

    def test_pale_fills_survive_black_and_white_print(self):
        """옅은 바탕(띠 · 라벨 · 첫 칸 · 선정안)은 흑백 인쇄에서 흰 바탕과 구분되게 밝기 93% 이하."""
        spec_ = importlib.util.spec_from_file_location("make_deck", SKILL / "scripts" / "make_deck.py")
        md = importlib.util.module_from_spec(spec_)
        spec_.loader.exec_module(md)
        for style in md.STYLES.values():
            for k in ("band", "first", "pale", "slot"):
                r, g, b = (int(style[k][i:i + 2], 16) for i in (0, 2, 4))
                self.assertLessEqual((0.299 * r + 0.587 * g + 0.114 * b) / 255, 0.93, k)
            self.assertGreaterEqual(min(style["f"].values()), 9)

    def test_overlong_input_is_warned(self):
        spec = {"title": "과업명", "kind": "보고", "chapters": [{"title": "장", "slides": [{
            "title": "제목" * 20, "cols": [[{"type": "table", "head": ["가"] * 9, "rows": [["1"] * 9] * 12}]]}]}]}
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "s.json"
            f.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            r = self.make("--spec", str(f), "--style", "form", "--out", str(Path(d) / "o.pptx"))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            for word in ("제목", "줄", "칸"):
                self.assertIn(word, r.stdout.split("확인 :", 1)[-1])


if __name__ == "__main__":
    unittest.main()
