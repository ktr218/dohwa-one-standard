"""저장소 점검. 바깥 패키지 없이 돈다 :  python -m unittest discover -s tests -v"""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
TEXT_EXT = {".md", ".json", ".toml", ".ps1", ".py", ".html", ".yml", ".txt"}
SKIP_DIRS = {".git", "__pycache__", "node_modules"}


def text_files():
    for p in ROOT.rglob("*"):
        if p.is_file() and p.suffix.lower() in TEXT_EXT and not (SKIP_DIRS & set(p.parts)):
            yield p


def read(p):
    return p.read_bytes().decode("utf-8-sig")


def front_matter(p):
    """머리말의 맨 윗단 키만 읽는다. 여러 줄로 접어 쓴 값(>- 또는 |)은 한 줄로 잇는다."""
    m = re.match(r"---\n(.*?)\n---\n", read(p).replace("\r\n", "\n"), re.S)
    if not m:
        return None
    out, key, folded = {}, None, False
    for line in m.group(1).split("\n"):
        indented = line[:1] in (" ", "\t")
        k = re.match(r"([A-Za-z_-]+):\s*(.*)", line)
        if k and not indented:
            key, value = k.group(1), k.group(2).strip()
            folded = value in (">", ">-", "|", "|-")
            out[key] = "" if folded else value.strip("\"'")
        elif indented and key and folded and line.strip():
            out[key] = (out[key] + " " + line.strip()).strip()
    return out


class SkillFormat(unittest.TestCase):
    def skills(self):
        return [d for d in SKILLS.iterdir() if d.is_dir()]

    def test_each_skill_has_valid_front_matter(self):
        self.assertTrue(self.skills(), "스킬 폴더가 없음")
        for d in self.skills():
            with self.subTest(skill=d.name):
                f = d / "SKILL.md"
                self.assertTrue(f.exists(), "SKILL.md 없음")
                fm = front_matter(f)
                self.assertIsNotNone(fm, "머리말(---) 없음")
                self.assertEqual(fm.get("name"), d.name, "name 이 폴더 이름과 다름")
                self.assertRegex(fm["name"], r"^[a-z0-9-]{1,64}$")
                desc = fm.get("description", "")
                self.assertTrue(desc, "description 없음")
                self.assertLessEqual(len(desc), 1024, "description 이 1,024자를 넘음")
                self.assertNotRegex(desc, r"[<>]", "description 에 꺾쇠 금지")

    def test_skill_body_under_500_lines(self):
        for d in self.skills():
            with self.subTest(skill=d.name):
                self.assertLess(len(read(d / "SKILL.md").splitlines()), 500)

    def test_referenced_files_exist(self):
        for d in self.skills():
            body = read(d / "SKILL.md")
            for rel in set(re.findall(r"`((?:references|scripts|assets)/[^`\s]+)`", body)):
                with self.subTest(skill=d.name, file=rel):
                    found = any(d.glob(rel)) if "*" in rel else (d / rel).exists()
                    self.assertTrue(found, "본문이 가리키는 파일이 없음")


class Configs(unittest.TestCase):
    def test_json_examples_parse_and_keys_are_empty(self):
        for p in (ROOT / "configs").rglob("*.json"):
            with self.subTest(file=p.name):
                data = json.loads(read(p))
                for name, server in data.get("mcpServers", {}).items():
                    for key, value in server.get("env", {}).items():
                        self.assertEqual(value, "", f"{name}.{key} 에 값이 들어 있음")

    def test_toml_examples_parse_and_keys_are_empty(self):
        try:
            import tomllib
        except ImportError:  # Python 3.10
            self.skipTest("tomllib 없음")
        for p in (ROOT / "configs").rglob("*.toml"):
            with self.subTest(file=p.name):
                data = tomllib.loads(read(p))
                for name, server in data.get("mcp_servers", {}).items():
                    for key, value in server.get("env", {}).items():
                        self.assertEqual(value, "", f"{name}.{key} 에 값이 들어 있음")

    def test_powershell_scripts_keep_bom(self):
        # 윈도우 PowerShell 5.1 은 BOM 이 없으면 한글을 깨뜨린다
        for p in ROOT.rglob("*.ps1"):
            with self.subTest(file=p.name):
                self.assertTrue(p.read_bytes().startswith(b"\xef\xbb\xbf"), "UTF-8 BOM 없음")


class BuildInSync(unittest.TestCase):
    def test_generated_copies_match_sources(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "build.py"), "--check"],
                           capture_output=True)
        self.assertEqual(r.returncode, 0, r.stdout.decode("utf-8", "replace"))


class Versions(unittest.TestCase):
    def test_plugin_marketplace_changelog_agree(self):
        plugin = json.loads(read(ROOT / ".claude-plugin" / "plugin.json"))["version"]
        market = json.loads(read(ROOT / ".claude-plugin" / "marketplace.json"))["plugins"][0]["version"]
        m = re.search(r"^## (\d+\.\d+\.\d+) \(\d{4}-\d{2}-\d{2}\)", read(ROOT / "CHANGELOG.md"), re.M)
        self.assertIsNotNone(m, "CHANGELOG.md 맨 위에 '## x.y.z (YYYY-MM-DD)' 가 없음")
        self.assertEqual(plugin, m.group(1))
        self.assertEqual(market, m.group(1))


class NothingPrivate(unittest.TestCase):
    """키 · 개인 경로 · 메일 주소가 들어오지 않았는지 본다. 사업명은 목록을 둘 수 없어 사람이 검토한다."""

    PATTERNS = {
        "API 키 꼴": r"\b(sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,})\b",
        "개인 폴더 경로": r"[A-Za-z]:\\Users\\(?!〔|[%$])[A-Za-z0-9._-]+\\",
        "메일 주소": r"\b[A-Za-z0-9._%+-]+@(?!anthropic\.com|users\.noreply\.github\.com)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "주민등록번호 꼴": r"\b\d{6}-[1-4]\d{6}\b",
    }

    def test_no_secrets_or_personal_paths(self):
        for p in text_files():
            if p.name == "test_repo.py":
                continue
            text = read(p)
            for label, pat in self.PATTERNS.items():
                with self.subTest(file=p.relative_to(ROOT).as_posix(), check=label):
                    self.assertIsNone(re.search(pat, text), f"{label} 이(가) 보임")


class Links(unittest.TestCase):
    def test_relative_markdown_links_resolve(self):
        for p in text_files():
            if p.suffix != ".md":
                continue
            for target in re.findall(r"\]\((?!https?://|#|mailto:)([^)\s]+)\)", read(p)):
                with self.subTest(file=p.relative_to(ROOT).as_posix(), link=target):
                    self.assertTrue((p.parent / target.split("#")[0]).exists(), "가리키는 파일이 없음")


if __name__ == "__main__":
    unittest.main()
