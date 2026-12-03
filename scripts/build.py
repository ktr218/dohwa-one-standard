"""딸린 파일을 만든다. 바깥 패키지 없이 Python 만 있으면 된다.

    python scripts/build.py           만들기
    python scripts/build.py --check   만들지 않고, 지금 파일이 원본과 맞는지만 본다(안 맞으면 종료 코드 1)

하는 일
- configs/ 의 설정 예시 원본을 스킬 안 assets/ 와 사이트 docs/ 로 복사한다.
- skills/dohwa-starter 를 docs/dohwa-starter-skill.zip 으로 묶는다(안에 dohwa-starter/ 폴더가 들어 있음).
"""
import io
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "dohwa-starter"
DOCS = ROOT / "docs"
ZIP = DOCS / "dohwa-starter-skill.zip"
FIXED_TIME = (2026, 1, 1, 0, 0, 0)  # 내용이 같으면 zip 도 같게

# 원본 → 사본 이름(스킬 assets/ 와 docs/ 에 같은 이름으로 둔다)
COPIES = {
    ROOT / "configs" / "claude" / "claude_desktop_config.example.json": "mcp_config_example.json",
    ROOT / "configs" / "codex" / "config.example.toml": "codex_config_example.toml",
    ROOT / "configs" / "codex" / "AGENTS.md": "AGENTS.md",
}


def norm(data: bytes) -> bytes:
    """줄 끝을 LF 로 맞춘다. 윈도우와 리눅스에서 같은 결과가 나오게."""
    return data.replace(b"\r\n", b"\n")


def planned_copies():
    out = {}
    for src, name in COPIES.items():
        data = norm(src.read_bytes())
        out[SKILL / "assets" / name] = data
        out[DOCS / name] = data
    return out


def skill_files(overrides):
    """zip 에 들어갈 (이름, 내용). ps1 은 BOM · CRLF 를 그대로 지킨다."""
    names = {}
    for p in SKILL.rglob("*"):
        if p.is_file() and "__pycache__" not in p.parts:
            data = p.read_bytes()
            if p.suffix.lower() == ".ps1":
                data = norm(data).replace(b"\n", b"\r\n")
            else:
                data = norm(data)
            names[p] = data
    names.update({p: d for p, d in overrides.items() if SKILL in p.parents})
    return sorted((p.relative_to(SKILL).as_posix(), d) for p, d in names.items())


def make_zip(files) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files:
            info = zipfile.ZipInfo("dohwa-starter/" + name, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
    return buf.getvalue()


def zip_listing(data: bytes):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return {i.filename: z.read(i.filename) for i in z.infolist()}


def main():
    check = "--check" in sys.argv
    copies = planned_copies()
    files = skill_files(copies)
    problems = []

    for path, data in copies.items():
        if check:
            if not path.exists() or norm(path.read_bytes()) != data:
                problems.append(f"사본이 원본과 다름 : {path.relative_to(ROOT).as_posix()}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

    want = {"dohwa-starter/" + n: d for n, d in files}
    if check:
        # 압축 결과는 환경마다 바이트가 다를 수 있어 안에 든 내용으로 견준다
        if not ZIP.exists() or zip_listing(ZIP.read_bytes()) != want:
            problems.append("zip 이 스킬 폴더와 다름 : docs/dohwa-starter-skill.zip")
    else:
        ZIP.write_bytes(make_zip(files))

    if check:
        for line in problems:
            print(line)
        print("맞음" if not problems else "python scripts/build.py 를 돌릴 것")
        return 1 if problems else 0
    print(f"{ZIP.name} : {len(files)}개 파일, {ZIP.stat().st_size:,}바이트")
    return 0


if __name__ == "__main__":
    sys.exit(main())
