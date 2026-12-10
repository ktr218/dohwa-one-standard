"""검토의견 점검 스크립트(review_check.py)와 review_types.json 점검."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "dohwa-reporting"
SCRIPT = SKILL / "scripts" / "review_check.py"
DATA = SKILL / "assets" / "review_types.json"


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


class ReviewCheck(unittest.TestCase):
    def test_list_runs(self):
        r = run_cli("--list")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("□ 단계", r.stdout)
        self.assertIn("□ 분야", r.stdout)
        self.assertIn("□ 시설", r.stdout)
        self.assertIn("기술심의", r.stdout)
        self.assertIn("water_pipe", r.stdout)

    def test_stage_and_disc_output(self):
        r = run_cli("--stage", "기술심의", "--disc", "water_pipe")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = r.stdout
        self.assertIn("□ 조건", out)
        items = re.findall(r"^□ \[[^\]]+\] .+\((자주|보통|가끔)\)$", out, re.M)
        self.assertGreaterEqual(len(items), 1, "유형이 1개 이상 나와야 함")
        self.assertIn("○ 묻는 말 :", out)
        self.assertIn("○ 조치 방향 :", out)
        self.assertIn("○ 근거 :", out)
        self.assertIn("※ 자주 · 보통 · 가끔은 나오는 정도를 셋으로 나눈 것임", out)

    def test_same_args_give_same_output(self):
        r1 = run_cli("--stage", "기술심의", "--disc", "water_pipe", "--fac", "urban")
        r2 = run_cli("--stage", "기술심의", "--disc", "water_pipe", "--fac", "urban")
        self.assertEqual(r1.returncode, 0, r1.stderr)
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertEqual(r1.stdout, r2.stdout)

    def test_no_percent_in_output(self):
        for args in (
            ("--list",),
            ("--stage", "기술심의", "--disc", "water_pipe"),
            ("--top", "100"),
        ):
            with self.subTest(args=args):
                r = run_cli(*args)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIsNone(re.search(r"\d+\s*%", r.stdout), "출력에 숫자 비율(%)이 있음")
                self.assertNotIn("%", r.stdout)

    def test_review_types_json_has_no_internal_metric_keys(self):
        raw = json.loads(DATA.read_text(encoding="utf-8"))
        forbidden = {"n", "share", "lift", "verdict"}

        def walk(obj):
            if isinstance(obj, dict):
                bad = forbidden & set(obj.keys())
                self.assertFalse(bad, f"금지 키 발견 : {bad}")
                for v in obj.values():
                    walk(v)
            elif isinstance(obj, list):
                for v in obj:
                    walk(v)

        walk(raw)

    def test_top_rejects_zero_and_negative(self):
        for bad in ("0", "-1", "-5"):
            with self.subTest(top=bad):
                r = run_cli("--top", bad)
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertTrue(r.stderr.strip())

    def test_filter_and_sort_exact_with_fixture_data(self):
        fixture = {
            "stages": ["기술심의", "재원협의"],
            "disc": {"water_pipe": "상수관로", "wwtp": "하수처리장"},
            "fac": {"urban": "도심지", "river": "하천횡단"},
            "fields": {"F1": "관로", "F2": "안전"},
            "acts": {"A1": "보고서 보완"},
            "types": [
                {
                    "code": "T02", "field": "F1", "item": "자주_일반_T02", "freq": "자주",
                    "stages": ["기술심의"], "disc": [], "fac": [],
                    "ask": "묻기", "act": "조치", "act_type": "A1", "basis": "기준",
                },
                {
                    "code": "T01", "field": "F1", "item": "자주_도심_T01", "freq": "자주",
                    "stages": ["기술심의"], "disc": ["water_pipe"], "fac": ["urban"],
                    "ask": "묻기", "act": "조치", "act_type": "A1", "basis": "기준",
                },
                {
                    "code": "T00", "field": "F2", "item": "보통_도심_T00", "freq": "보통",
                    "stages": ["기술심의"], "disc": ["water_pipe"], "fac": ["urban"],
                    "ask": "묻기", "act": "조치", "act_type": "A1", "basis": "기준",
                },
                {
                    "code": "T03", "field": "F2", "item": "가끔_일반_T03", "freq": "가끔",
                    "stages": ["기술심의"], "disc": ["water_pipe"], "fac": [],
                    "ask": "묻기", "act": "조치", "act_type": "A1", "basis": "기준",
                },
                {
                    "code": "T04", "field": "F1", "item": "제외_다른단계_T04", "freq": "자주",
                    "stages": ["재원협의"], "disc": ["water_pipe"], "fac": ["urban"],
                    "ask": "묻기", "act": "조치", "act_type": "A1", "basis": "기준",
                },
                {
                    "code": "T05", "field": "F1", "item": "제외_다른분야_T05", "freq": "자주",
                    "stages": ["기술심의"], "disc": ["wwtp"], "fac": ["urban"],
                    "ask": "묻기", "act": "조치", "act_type": "A1", "basis": "기준",
                },
                {
                    "code": "T06", "field": "F1", "item": "제외_다른시설_T06", "freq": "자주",
                    "stages": ["기술심의"], "disc": ["water_pipe"], "fac": ["river"],
                    "ask": "묻기", "act": "조치", "act_type": "A1", "basis": "기준",
                },
                {
                    "code": "T01B", "field": "F1", "item": "자주_일반_T01B", "freq": "자주",
                    "stages": ["기술심의"], "disc": [], "fac": [],
                    "ask": "묻기", "act": "조치", "act_type": "A1", "basis": "기준",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as d:
            fp = Path(d) / "fixture.json"
            fp.write_text(json.dumps(fixture, ensure_ascii=False), encoding="utf-8")

            r = run_cli("--data", str(fp), "--stage", "기술심의", "--disc", "water_pipe", "--fac", "urban")
            self.assertEqual(r.returncode, 0, r.stderr)
            found = re.findall(r"^□ \[[^\]]+\] (\S+) \((?:자주|보통|가끔)\)$", r.stdout, re.M)
            # 포함 : T01(자주·시설겹침), T01B(자주·일반·code 앞), T02(자주·일반·code 뒤), T00(보통·시설겹침), T03(가끔·일반)
            # 제외 : T04(다른 단계), T05(다른 분야), T06(다른 시설)
            self.assertEqual(found, [
                "자주_도심_T01",
                "자주_일반_T01B",
                "자주_일반_T02",
                "보통_도심_T00",
                "가끔_일반_T03",
            ])

            r_top = run_cli("--data", str(fp), "--stage", "기술심의", "--disc", "water_pipe", "--fac", "urban", "--top", "2")
            self.assertEqual(r_top.returncode, 0, r_top.stderr)
            found_top = re.findall(r"^□ \[[^\]]+\] (\S+) \((?:자주|보통|가끔)\)$", r_top.stdout, re.M)
            self.assertEqual(found_top, ["자주_도심_T01", "자주_일반_T01B"])

            # 빈 결과 안내 : 단계 조건이 있으면 단계 조건 안내, 없으면 분야 · 시설 조건 안내
            r_empty_stage = run_cli("--data", str(fp), "--stage", "재원협의", "--disc", "wwtp", "--fac", "river")
            self.assertEqual(r_empty_stage.returncode, 0, r_empty_stage.stderr)
            self.assertIn("단계 조건을 빼고 다시 보라", r_empty_stage.stdout)

            fixture_strict = dict(fixture, types=[t for t in fixture["types"] if t["disc"]])
            fp2 = Path(d) / "fixture_strict.json"
            fp2.write_text(json.dumps(fixture_strict, ensure_ascii=False), encoding="utf-8")
            r_empty_no_stage = run_cli("--data", str(fp2), "--disc", "wwtp", "--fac", "river")
            self.assertEqual(r_empty_no_stage.returncode, 0, r_empty_no_stage.stderr)
            self.assertIn("분야 · 시설 조건을 줄여 보라", r_empty_no_stage.stdout)


if __name__ == "__main__":
    unittest.main()
