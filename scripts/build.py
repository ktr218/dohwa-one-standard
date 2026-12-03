"""딸린 파일을 만든다. 바깥 패키지 없이 Python 만 있으면 된다.

    python scripts/build.py           만들기
    python scripts/build.py --check   만들지 않고, 지금 파일이 원본과 맞는지만 본다(안 맞으면 종료 코드 1)

하는 일
- configs/ 의 설정 예시 원본을 dohwa-starter 스킬 안 assets/ 와 사이트 docs/ 로 복사한다.
- skills/ 의 스킬마다 docs/<스킬 이름>-skill.zip 을 만든다(안에 <스킬 이름>/ 폴더). 앱의 스킬 올리기용.
- 모든 스킬을 docs/dohwa-one-standard-skills.zip 하나로 묶는다. 스킬 폴더에 통째로 풀어 쓰는 용.
"""
import io
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
STARTER = SKILLS / "dohwa-starter"
DOCS = ROOT / "docs"
ALL_ZIP = "dohwa-one-standard-skills.zip"
FIXED_TIME = (2026, 1, 1, 0, 0, 0)  # 내용이 같으면 zip 도 같게
TEXT_EXT = {".md", ".json", ".toml", ".py", ".txt", ".yml", ".yaml", ".js", ".html", ".css", ".csv"}

# 원본 → 사본 이름(dohwa-starter 의 assets/ 와 docs/ 에 같은 이름으로 둔다)
COPIES = {
    ROOT / "configs" / "claude" / "claude_desktop_config.example.json": "mcp_config_example.json",
    ROOT / "configs" / "codex" / "config.example.toml": "codex_config_example.toml",
    ROOT / "configs" / "codex" / "AGENTS.md": "AGENTS.md",
}


def norm(data: bytes) -> bytes:
    """줄 끝을 LF 로 맞춘다. 윈도우와 리눅스에서 같은 결과가 나오게."""
    return data.replace(b"\r\n", b"\n")


def skill_dirs():
    return sorted(d for d in SKILLS.iterdir() if d.is_dir() and (d / "SKILL.md").exists())


def planned_copies():
    out = {}
    for src, name in COPIES.items():
        data = norm(src.read_bytes())
        out[STARTER / "assets" / name] = data
        out[DOCS / name] = data
    return out


def skill_files(skill: Path, overrides):
    """zip 에 들어갈 {이름: 내용}. ps1 은 BOM · CRLF 를 지키고, 글 파일은 LF 로 맞춘다."""
    found = {}
    for p in skill.rglob("*"):
        if not p.is_file() or "__pycache__" in p.parts or p.suffix == ".pyc":
            continue
        data = p.read_bytes()
        ext = p.suffix.lower()
        if ext == ".ps1":
            data = norm(data).replace(b"\n", b"\r\n")
        elif ext in TEXT_EXT:
            data = norm(data)
        found[p] = data
    found.update({p: d for p, d in overrides.items() if skill in p.parents})
    return {skill.name + "/" + p.relative_to(skill).as_posix(): d for p, d in found.items()}


def make_zip(files) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, files[name])
    return buf.getvalue()


def zip_listing(path: Path):
    with zipfile.ZipFile(io.BytesIO(path.read_bytes())) as z:
        return {i.filename: z.read(i.filename) for i in z.infolist()}


def main():
    check = "--check" in sys.argv
    copies = planned_copies()
    problems = []

    for path, data in copies.items():
        if check:
            if not path.exists() or norm(path.read_bytes()) != data:
                problems.append(f"사본이 원본과 다름 : {path.relative_to(ROOT).as_posix()}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

    zips = {}
    everything = {}
    for skill in skill_dirs():
        files = skill_files(skill, copies)
        zips[f"{skill.name}-skill.zip"] = files
        everything.update(files)
    zips[ALL_ZIP] = everything

    for name, files in zips.items():
        path = DOCS / name
        if check:
            # 압축 결과는 환경마다 바이트가 다를 수 있어 안에 든 내용으로 견준다
            if not path.exists() or zip_listing(path) != files:
                problems.append(f"zip 이 스킬 폴더와 다름 : docs/{name}")
        else:
            path.write_bytes(make_zip(files))
            print(f"{name} : {len(files)}개 파일, {path.stat().st_size:,}바이트")

    if check:
        stale = [p.name for p in DOCS.glob("*-skill.zip") if p.name not in zips]
        problems += [f"스킬이 없는 zip 이 남아 있음 : docs/{n}" for n in stale]
        for line in problems:
            print(line)
        print("맞음" if not problems else "python scripts/build.py 를 돌릴 것")
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
