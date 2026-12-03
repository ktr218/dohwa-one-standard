# Codex(GPT) · Antigravity(Gemini) 에서 쓰기

같은 스킬 폴더와 같은 연결 도구를 세 도구에서 함께 쓴다. 도구마다 다른 것은 「어느 폴더에 두느냐」 와 「설정 파일 모양」 뿐이다. 아래 경로는 2026년 12월 공식 문서 기준이고, 판이 바뀌면 달라질 수 있으니 안 읽히면 각 도구의 문서를 다시 본다.

## 한눈에

| | Claude | Codex (GPT) | Antigravity (Gemini) |
|---|---|---|---|
| 스킬 폴더 | `%USERPROFILE%\.claude\skills\` | `%USERPROFILE%\.agents\skills\` | `%USERPROFILE%\.gemini\config\skills\` |
| 늘 적용 규칙 | (이 스킬이 맡음) | `%USERPROFILE%\.codex\AGENTS.md` | `%USERPROFILE%\.gemini\GEMINI.md` |
| 연결 도구 설정 | `%APPDATA%\Claude\claude_desktop_config.json` | `%USERPROFILE%\.codex\config.toml` | `%USERPROFILE%\.gemini\config\mcp_config.json` |
| 설정 예시 | `assets/mcp_config_example.json` | `assets/codex_config_example.toml` | `assets/mcp_config_example.json` (같은 모양) |

사업 폴더 하나에만 적용하려면 그 폴더 안에 둔다 : 스킬은 `.agents\skills\`, 규칙은 폴더의 `AGENTS.md`(Codex · Antigravity 둘 다 읽음).

## 1. 스킬 넣기

`dohwa-starter` 폴더를 통째로 위 표의 스킬 폴더 아래에 복사한다. 폴더가 없으면 만든다. PowerShell 로 하면 다음과 같다(스킬 폴더가 있는 곳에서 실행).

Codex

```powershell
Copy-Item -Recurse .\dohwa-starter "$env:USERPROFILE\.agents\skills\dohwa-starter"
```

Antigravity

```powershell
Copy-Item -Recurse .\dohwa-starter "$env:USERPROFILE\.gemini\config\skills\dohwa-starter"
```

도구를 다시 켠 뒤 「도화 입문 세팅 점검해 줘」 라고 하면 읽힌다.

묶음 전체(어투 · 직무별 스킬 포함)를 넣으려면 올인원 zip(`dohwa-one-standard-skills.zip`)을 받아 같은 스킬 폴더에 푼다. 스킬 폴더 8개가 나란히 놓이면 된다.

## 2. 늘 적용 규칙 넣기

스킬은 필요할 때만 읽힌다. 문서 형식 규칙을 모든 대화에 늘 적용하려면 `assets/AGENTS.md` 를 규칙 파일로 복사한다.

- 그 자리에 이미 내용이 있는 파일이 있으면 덮어쓰지 말고, 열어서 끝에 덧붙인다.
- Codex : `%USERPROFILE%\.codex\AGENTS.md`
- Antigravity : `%USERPROFILE%\.gemini\GEMINI.md` (같은 내용, 파일 이름만 다름)

## 3. 연결 도구(MCP)

Codex — 둘 가운데 하나

- 설정 파일 : `%USERPROFILE%\.codex\config.toml` 을 복사해 둔 뒤 `assets/codex_config_example.toml` 내용을 끝에 덧붙이고 `LAW_OC` 를 채운다.
- 명령 :

```powershell
codex mcp add kordoc -- cmd /c npx -y -p kordoc kordoc-mcp
```

```powershell
codex mcp add hwp-file -- cmd /c npx -y hwp-mcp
```

```powershell
codex mcp add korean-law-mcp --env LAW_OC=본인값 -- cmd /c npx -y korean-law-mcp
```

Antigravity

- 앱 : 왼쪽 Customizations → Installed → MCP Servers 에서 설정 파일 경로를 복사해 연다. IDE : 에이전트 창의 「…」 → MCP Servers → Manage MCP Servers → View raw config.
- 열린 `mcp_config.json` 에 `assets/mcp_config_example.json` 의 `mcpServers` 항목을 옮겨 적고 `LAW_OC` 를 채운다. 모양은 Claude 와 같다.

## 4. 도구마다 다른 점

- PPT · 엑셀 · 워드 · PDF : Claude 는 앱에 스킬이 들어 있다. Codex 는 앱의 문서 · 스프레드시트 · 프레젠테이션 플러그인을 켜면 된다. Antigravity 는 따로 없으면 Python 으로 파일을 만들게 되므로 결과 모양을 더 꼼꼼히 본다.
- HWPX : 세 도구 모두 hwp-file 연결 도구로 같은 방식.
- 깃허브 : 세 도구 모두 `gh` 명령을 쓴다(설치 · 로그인은 `install.md` 1-6).
- 「되돌리기 어려운 일은 묻고 한다」 는 규칙은 같지만, 자동 승인 범위는 도구마다 설정이 다르다. 처음에는 명령 실행 · 파일 쓰기를 매번 묻는 모드로 둔다.
- 사내 자료를 어느 서비스에 올려도 되는지는 회사 방침을 따른다. 계정이 회사 계약 계정인지, 개인 계정인지 먼저 확인한다.

## 5. 확인

`scripts/check_setup.ps1` 이 세 도구의 설치 여부, 스킬 · 규칙 파일 · 연결 도구 등록을 함께 보여 준다.
