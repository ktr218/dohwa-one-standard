# DOHWA ONE Standard · Starter 한 장 안내

상하수도 설계 실무자가 Claude 를 처음 깔고 그날 바로 업무 문서에 쓰기 위한 묶음이다. 걸리는 시간은 30분쯤. GPT Codex · Gemini Antigravity 에서도 같은 묶음을 쓸 수 있다(아래 해당 절).

들어 있는 것

- 스킬 zip : https://ktr218.github.io/dohwa-one-standard/dohwa-starter-skill.zip (풀면 `dohwa-starter` 폴더가 나옴)
- 안내 사이트 : https://ktr218.github.io/dohwa-one-standard/
- 아래에서 `dohwa-starter\` 는 zip 을 푼 폴더를 가리킨다(저장소에서는 `skills\dohwa-starter\`).
- 막히면 [FAQ](faq.md), 지킬 기준은 [보안 · 품질 기준](../policies/security.md)

## 1단계. Claude Desktop 설치 (5분)

1. claude.com/download 에서 데스크톱 앱을 받아 설치하고 회사에서 받은 계정으로 로그인한다.
2. PPT · 엑셀 · 워드 · PDF 기능은 앱에 들어 있다. 따로 깔 것이 없다.

## 2단계. 스킬 넣기 (2분)

둘 가운데 하나만 한다.

- 앱에서 : 설정 → 스킬(기능) → 스킬 올리기 에서 받은 zip 을 고른다. (메뉴 이름은 앱 판에 따라 조금 다를 수 있다.)
- 폴더로 : `dohwa-starter` 폴더를 통째로 `C:\Users\〔내 계정〕\.claude\skills\` 아래에 복사한다. (Code 탭 · Claude Code 에서 읽힌다.)

넣은 뒤 Claude 에게 이렇게 말하면 된다.

```
도화 입문 세팅 점검해 줘
```

Claude 가 점검 스크립트를 돌려 무엇이 있고 없는지 표로 보여 주고, 빠진 것을 한 단계씩 안내한다. 점검은 읽기만 하고 PC 를 고치지 않는다.

### 묶음 전체를 넣으려면

입문 세팅 말고도 실무 어투, PM, 설계 검토, 수량 · 내역, 보고서, 품질관리, 개발지원 스킬이 있다.

- 한꺼번에 : https://ktr218.github.io/dohwa-one-standard/dohwa-one-standard-skills.zip 을 받아 `C:\Users\〔내 계정〕\.claude\skills\` 에 푼다.
- 하나씩 : 안내 사이트의 스킬 목록에서 필요한 것만 받아 스킬 올리기에서 고른다.
- 직무별 스킬은 초안이다. 결과를 꼭 확인하고, 이상한 점은 알려 준다.

## 3단계. 바탕 프로그램 (10분)

PowerShell 에 한 줄씩 붙여 넣는다. 회사 보안 프로그램이 막으면 전산 담당자에게 허용을 요청한다.

```powershell
winget install OpenJS.NodeJS.LTS
```

```powershell
winget install Git.Git
```

```powershell
winget install GitHub.cli
```

## 4단계. 연결 도구 세 가지 (10분)

외부 도구는 내 PC 에서 내 권한으로 돈다. 부서에 배포하기 전에는 [설치 전 검토](../policies/tool-review.md)를 거치고, 검토한 판 번호를 붙여 쓴다. 지금 예시는 개인이 시험해 보는 용도다.

| 도구 | 하는 일 | 준비물 |
|---|---|---|
| kordoc | HWP · HWPX · PDF 읽기 | 없음 |
| hwp-file | HWPX 만들기 · 고치기 | 없음 |
| korean-law-mcp | 법령 · 조례 · 판례 조회 | 법제처 Open API 아이디(본인 신청, open.law.go.kr) |

1. Claude Desktop → 설정 → 개발자 → 구성 편집 으로 설정 파일 폴더를 연다.
2. `claude_desktop_config.json` 을 먼저 복사해 둔다.
3. `dohwa-starter\assets\mcp_config_example.json` 의 내용을 옮겨 적고, `LAW_OC` 에 본인 아이디를 넣는다.
4. 앱을 트레이에서 완전히 끈 뒤 다시 켠다.

자세한 설명과 막혔을 때 볼 곳 : `dohwa-starter\references\install.md`

## 5단계. 첫 사용 (바로)

작업 폴더에 파일을 넣고, 〔 〕 만 바꿔 붙여 넣는다. 더 많은 예시는 `dohwa-starter\references\first-prompts.md`.

- 보고서 초안

```
〔과업지시서.hwpx〕 와 〔기초자료.xlsx〕 를 읽고 「제1장 과업의 개요」 초안을 HWPX 로 만들어 줘. 〔양식.hwpx〕 의 번호 체계를 따르고, 자료에 없는 값은 [확인 필요] 로 남겨.
```

- 심의 PPT

```
〔심의자료_양식.pptx〕 의 장 순서를 지키고 〔보고서_요약.hwpx〕 의 수치로 기술심의 PPT 를 양식형과 디자인형 두 벌로 만들어 줘.
```

- 내역 엑셀 검토

```
〔내역서.xlsx〕 에서 수량 × 단가 = 금액이 안 맞는 줄과 합계 수식이 값으로 굳은 칸을 찾아 표로 정리해 줘. 원본은 건드리지 마.
```

- 법령 조회

```
하수도법상 공공하수도 설치 인가 절차를 단계별로 정리하고, 단계마다 근거 조문과 시행일을 붙여 줘.
```

- 깃허브

```
〔조직/저장소〕 를 이 폴더에 받아서 폴더 구조와 실행 방법을 한 쪽으로 설명해 줘. 아직 아무것도 고치지 마.
```

## 이 스킬이 지키는 문서 규칙

- 보고서 파일은 HWPX. HWP 는 한글에서 HWPX 로 저장한 사본으로 작업
- 기호 □ → ○ → - → · , 보충 ※ , 결과 ⇨. 굵게 · ### · 이모지 없음
- 숫자와 단위 붙여 쓰기(12,000㎥/일 · D600mm · L=3.2km), 이상 · 이하는 띄움, 넓이는 ㎢
- 받지 않은 값은 지어내지 않고 [확인 필요]
- 회사 양식 · 기존 성과품이 있으면 칸 단위까지 그대로
- 문서 유형(보고서 · 검토의견 · 조치계획 · 공문)에 맞는 끝맺음 한 가지만

## 꼭 지킬 것

- 사내 자료 · 발주처 자료 · 개인정보를 웹 검색어나 바깥 사이트에 넣지 않는다.
- 키 · 비밀번호는 채팅에 붙여 넣지 않고 설정 파일에 본인이 직접 넣는다.
- Claude 가 만든 것은 검토용 초안이다. 수치 · 법령 · 기준은 담당 기술자가 원문과 대조한 뒤 쓴다.
- 지우기 · 덮어쓰기 · 올리기는 Claude 가 묻고 나서 한다. 원본은 늘 사본을 떠 두고 맡긴다.

## GPT Codex · Gemini Antigravity 도 쓰는 사람

같은 스킬 폴더와 같은 연결 도구를 그대로 쓴다. 두는 곳만 다르다.

| | Codex (GPT) | Antigravity (Gemini) |
|---|---|---|
| 스킬 폴더 복사할 곳 | `C:\Users\〔내 계정〕\.agents\skills\` | `C:\Users\〔내 계정〕\.gemini\config\skills\` |
| 늘 적용 규칙 | `dohwa-starter\assets\AGENTS.md` → `.codex\AGENTS.md` | 같은 파일 → `.gemini\GEMINI.md` |
| 연결 도구 설정 | `.codex\config.toml` 끝에 `assets\codex_config_example.toml` 덧붙이기 | `.gemini\config\mcp_config.json` 에 `assets\mcp_config_example.json` 옮겨 적기 |

- 이미 내용이 있는 규칙 · 설정 파일은 덮어쓰지 말고 복사해 둔 뒤 끝에 덧붙인다.
- 넣은 뒤 도구를 다시 켜고 「도화 입문 세팅 점검해 줘」 라고 하면 세 도구 상태를 함께 보여 준다.
- 자세한 것 : `dohwa-starter\references\other-tools.md`

## 영상도 만들려면

- 쉬운 길 : PowerPoint 모핑 → 「비디오 만들기」 로 내보내기, 화면 녹화(Win+Alt+R)
- 실사 컷 · 내레이션 목소리 : Higgsfield(유료). Claude Desktop → 설정 → 커넥터 → 사용자 지정 커넥터 추가에 `https://mcp.higgsfield.ai/mcp` 를 넣고 로그인. 생성마다 크레딧이 든다.
- 자르기 · 이어 붙이기 · 용량 맞추기 : `winget install Gyan.FFmpeg`
- 순서와 주의할 점 : `dohwa-starter\references\video.md`

## 더 쓰고 싶으면

- 있으면 좋은 것 : 토지 조회(용도지역 · 도시계획시설, 브이월드 키 필요), 브라우저(앱 내장 · Claude in Chrome)
- 고급 : QGIS 연결, 한글 프로그램 직접 조작, Chrome DevTools
- 설치법은 모두 `dohwa-starter\references\install.md` 3 · 4절
