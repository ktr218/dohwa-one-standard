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


class Templates(unittest.TestCase):
    def test_every_type_and_style_has_a_template(self):
        for t in TYPES["types"]:
            body = sum(len(c["slides"]) for c in t["chapters"])
            for style, meta in TYPES["styles"].items():
                p = TEMPLATES / f"{t['key']}_{style}.pptx"
                self.assertTrue(p.exists(), f"템플릿 없음 : {p.name}")
                want = 2 + body + (len(t["chapters"]) if meta["divider"] else 0)
                self.assertEqual(slide_count(p), want, f"{p.name} 장 수")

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
        body = sum(len(c["slides"]) for c in spec["chapters"])
        with tempfile.TemporaryDirectory() as d:
            for style, meta in TYPES["styles"].items():
                out = Path(d) / f"ex_{style}.pptx"
                r = self.make("--spec", str(SKILL / "assets" / "example_spec.json"), "--style", style, "--out", str(out))
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertEqual(slide_count(out), 2 + body + (len(spec["chapters"]) if meta["divider"] else 0))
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
