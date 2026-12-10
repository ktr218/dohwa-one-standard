# -*- coding: utf-8 -*-
"""DOHWA ONE 사업비 확인 훅 : 막을 것은 막고 통과할 것은 통과하는지, 설치 도구가 기존 설정을 지키는지"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "configs" / "claude-code" / "dohwa-one-gate" / "dohwa_one_gate.py"
INSTALL = ROOT / "configs" / "claude-code" / "dohwa-one-gate" / "install.py"
COST = "D800 상수관로 12km 총사업비: 28,496,469,418원 입니다."
RESULT = [dict(type="text", text='{"합계":{"총사업비_원":28496469418,"개략공사비_원":24822168000}}')]


def run(mode, data):
    r = subprocess.run([sys.executable, str(GATE), mode], input=json.dumps(data).encode("utf-8"), capture_output=True)
    return r.returncode, r.stdout.decode("utf-8")


class Gate(unittest.TestCase):
    def setUp(self):
        self.sid = "unittest-%d-%s" % (os.getpid(), self.id().split(".")[-1])
        self.addCleanup(self._clean)

    def _clean(self):
        p = Path(tempfile.gettempdir()) / ("dohwa_one_gate_%s.json" % self.sid)
        if p.exists():
            p.unlink()

    def check(self, text, **more):
        code, out = run("check", dict(session_id=self.sid, last_assistant_message=text, **more))
        self.assertEqual(code, 0)
        return json.loads(out) if out else None

    def mark(self):
        run("mark", dict(session_id=self.sid, tool_name="mcp__dohwa-one__cost_report", tool_response=RESULT))

    def test_amount_without_tool_is_blocked(self):
        out = self.check(COST)
        self.assertEqual(out["decision"], "block")
        self.assertIn("28,496,469,418원", out["reason"])

    def test_second_pass_is_not_blocked(self):
        self.assertIsNone(self.check(COST, stop_hook_active=True))

    def test_tool_amount_passes(self):
        self.mark()
        self.assertIsNone(self.check(COST))
        self.assertIsNone(self.check("총사업비는 약 284.96억원(공사비 248억원)입니다."))

    def test_changed_amount_is_blocked_even_after_tool(self):
        self.mark()
        self.assertEqual(self.check("총사업비는 269.6억원으로 봅니다.")["decision"], "block")

    def test_tool_input_numbers_do_not_count(self):
        run("mark", dict(session_id=self.sid, tool_input=dict(memo="31,200,000,000"), tool_response="결과 없음"))
        self.assertEqual(self.check("공사비는 31,200,000,000원입니다.")["decision"], "block")

    def test_declared_outside_amount_passes(self):
        self.assertIsNone(self.check("받은 내역서의 공사비는 31,200,000,000원 (DOHWA ONE 도구로 계산한 값이 아님 · 출처 내역서)"))

    def test_other_money_is_ignored(self):
        self.assertIsNone(self.check("서버 요금은 월 1,500,000원입니다."))
        self.assertIsNone(self.check("사업비 단가는 ㎥당 350,000원입니다."))

    def test_broken_input_never_blocks(self):
        r = subprocess.run([sys.executable, str(GATE), "check"], input=b"{{", capture_output=True)
        self.assertEqual((r.returncode, r.stdout), (0, b""))


class Install(unittest.TestCase):
    def test_install_twice_then_remove_keeps_other_settings(self):
        with tempfile.TemporaryDirectory() as home:
            cfg = Path(home) / ".claude" / "settings.json"
            cfg.parent.mkdir()
            before = {"permissions": {"allow": ["Bash(ls:*)"]}, "model": "x",
                      "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo other"}]}]}}
            cfg.write_text(json.dumps(before), encoding="utf-8")
            env = dict(os.environ, USERPROFILE=home, HOME=home)
            for _ in range(2):
                subprocess.run([sys.executable, str(INSTALL)], env=env, check=True, capture_output=True)
            d = json.loads(cfg.read_text(encoding="utf-8"))
            self.assertEqual(len(d["hooks"]["Stop"]), 2)
            self.assertEqual(len(d["hooks"]["PostToolUse"]), 1)
            self.assertIn("mcp__dohwa-one__*", d["permissions"]["allow"])
            self.assertTrue((cfg.parent / "hooks" / "dohwa_one_gate.py").exists())
            subprocess.run([sys.executable, str(INSTALL), "--remove"], env=env, check=True, capture_output=True)
            self.assertEqual(json.loads(cfg.read_text(encoding="utf-8")), before)


if __name__ == "__main__":
    unittest.main()
