# configs

AI 도구별 설정 예시의 원본이다. 키 자리는 비어 있다. 각자 자기 PC 의 설정 파일에 옮겨 적고 키는 직접 넣는다.

| 폴더 | 파일 | 옮겨 적을 곳 |
|---|---|---|
| `claude/` | `claude_desktop_config.example.json` | `%APPDATA%\Claude\claude_desktop_config.json` (설정 → 개발자 → 구성 편집) |
| `codex/` | `config.example.toml` | `%USERPROFILE%\.codex\config.toml` 끝에 덧붙임 |
| `codex/` | `AGENTS.md` | `%USERPROFILE%\.codex\AGENTS.md` (늘 적용 규칙) |
| `claude-code/dohwa-one-gate/` | `install.py` · `dohwa_one_gate.py` | Claude Code 사용자 설정(`~/.claude/settings.json`)에 설치 도구가 넣음 — DOHWA ONE 사업비 확인 훅 |
| `antigravity/` | (Claude 와 같은 JSON) | `%USERPROFILE%\.gemini\config\mcp_config.json` |
| `antigravity/` | (Codex 의 AGENTS.md 와 같은 내용) | `%USERPROFILE%\.gemini\GEMINI.md` |

- 이미 내용이 있는 설정 파일은 덮어쓰지 말고 복사해 둔 뒤 항목만 더한다.
- 여기를 고친 뒤 `python scripts/build.py` 를 돌리면 스킬 안 `assets/` 와 사이트 `docs/` 의 사본이 맞춰진다. 사본을 직접 고치지 않는다.
- 사내 배포용으로 쓸 때는 `policies/tool-review.md` 에 따라 검토한 판 번호를 명령에 붙인다(`패키지@판번호`).
- 직무별 프로파일(PM · 설계 · 수량 내역 등)은 스킬이 생기면 이 아래에 더한다.
