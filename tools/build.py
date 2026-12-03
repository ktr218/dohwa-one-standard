"""랜딩 페이지에 딸린 파일을 만든다. 바깥 패키지 없이 Python 만 있으면 된다.

    python tools/build.py

하는 일
- skills/dohwa-starter 를 docs/dohwa-starter-skill.zip 으로 묶는다(안에 dohwa-starter/ 폴더가 들어 있음).
- 스킬의 설정 예시 · 규칙 파일을 docs/ 로 복사한다. 원본은 스킬 쪽이다.
"""
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "dohwa-starter"
DOCS = ROOT / "docs"
FIXED_TIME = (2026, 1, 1, 0, 0, 0)  # 내용이 같으면 zip 도 같게


def main():
    out = DOCS / "dohwa-starter-skill.zip"
    files = sorted(p for p in SKILL.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            info = zipfile.ZipInfo("dohwa-starter/" + p.relative_to(SKILL).as_posix(), FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, p.read_bytes())
    for name in ("mcp_config_example.json", "codex_config_example.toml", "AGENTS.md"):
        shutil.copyfile(SKILL / "assets" / name, DOCS / name)
    print(f"{out.name} : {len(files)}개 파일, {out.stat().st_size:,}바이트")


if __name__ == "__main__":
    main()
