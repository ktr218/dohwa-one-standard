# dohwa-starter — 도화 AI 입문 세팅

상하수도 설계 실무자가 AI 를 처음 깐 날 바로 업무 문서에 쓰기 위한 기본 세팅 스킬입니다. Claude · GPT Codex · Gemini Antigravity 에서 같은 폴더 그대로 씁니다.

> ## 가장 쉬운 시작 (30분)
>
> 1. **[여기를 눌러 안내 사이트 열기](https://ktr218.github.io/dohwa-starter/)** → **스킬 받기 (zip)**
> 2. Claude Desktop 설정의 스킬 올리기에서 받은 zip 을 고릅니다.
> 3. 채팅창에 `도화 입문 세팅 점검해 줘` 라고 보냅니다.
>
> AI 가 내 PC 를 점검해 표로 보여 주고, 빠진 도구를 한 단계씩 안내합니다. 점검은 읽기만 하고 PC 를 고치지 않습니다.

도화엔지니어링 실무를 참고해 만들었습니다. 회사가 공식 배포하는 자료는 아닙니다.

## 무엇을 하나

| 하는 일 | 내용 |
|---|---|
| 세팅 점검 · 안내 | 필요한 도구가 깔려 있는지 보고, 빠진 것을 「꼭 필요 / 있으면 좋음 / 고급」 으로 나눠 안내 |
| 실무 문서 규칙 | 보고서 · 검토의견 · 조치계획 · 공문 · 심의 PPT · 내역 엑셀을 회사 실무 형식으로 작성 |
| 영상 제작 | 콘티 → 원고 → 목소리 → 화면 → 편집 순서와 Higgsfield · ffmpeg 쓰는 법 |
| 첫 사용 예시 | 업무별로 복사해 쓰는 문장 |

## 도구 묶음

| 구분 | 도구 | 하는 일 |
|---|---|---|
| 꼭 필요 | [kordoc](https://github.com/chrisryugj/kordoc) | HWP · HWPX · PDF 읽기 |
| 꼭 필요 | [hwp-mcp](https://github.com/treesoop/hwp-mcp) (hwp-file) | HWPX 만들기 · 고치기 |
| 꼭 필요 | [korean-law-mcp](https://github.com/chrisryugj/korean-law-mcp) | 법령 · 조례 · 판례 조회 |
| 꼭 필요 | GitHub CLI | 저장소 받기 · 올리기 |
| 있으면 좋음 | [korean-land-mcp](https://github.com/UrbanWatcherKr/korean-land-mcp) | 필지 용도지역 · 도시계획시설 조회 |
| 있으면 좋음 | 브라우저 | 웹 자료 조사 |
| 있으면 좋음 | [Higgsfield](https://higgsfield.ai/mcp) 커넥터 · ffmpeg | 홍보 · 시연 영상(실사 컷 · 내레이션 · 편집) |
| 고급 | [QGIS MCP](https://github.com/jjsantos01/qgis_mcp) | QGIS 조작 |
| 고급 | 한글 COM 연결 | 켜 둔 한글 프로그램 조작 |

PPT · 엑셀 · 워드 · PDF 는 Claude Desktop에 들어 있는 스킬을 그대로 씁니다. 각 도구는 만든 분들의 것이며, 이 저장소는 설치 안내와 설정 예시만 담습니다.

## 문서 규칙 요약

- 보고서 파일은 HWPX. HWP 는 HWPX 로 저장한 사본으로 작업
- 기호 □ → ○ → - → · , 보충 ※ , 결과 ⇨. 굵게 · ### · 이모지 없음
- 숫자와 단위 붙여 쓰기(12,000㎥/일 · D600mm · L=3.2km), 이상 · 이하는 띄움, 넓이는 ㎢
- 받지 않은 값은 지어내지 않고 [확인 필요]
- 문서 유형(보고서 · 검토의견 · 조치계획 · 공문)에 맞는 끝맺음 한 가지만
- 회사 양식 · 기존 성과품이 있으면 칸 단위까지 그대로

말투를 더 깊게 다루려면 [civil-engineer-tone](https://github.com/ktr218/civil-engineer-tone) 을 함께 씁니다.

## 설치

### Claude Desktop

- 앱 : 설정 → 스킬 올리기에서 [zip](https://ktr218.github.io/dohwa-starter/dohwa-starter-skill.zip) 선택
- 폴더 : 압축을 풀어 `%USERPROFILE%\.claude\skills\dohwa-starter` 에 복사

### GPT Codex

```powershell
Copy-Item -Recurse .\dohwa-starter "$env:USERPROFILE\.agents\skills\dohwa-starter"
```

늘 적용 규칙은 `skills/dohwa-starter/assets/AGENTS.md` 를 `%USERPROFILE%\.codex\AGENTS.md` 로 둡니다.

### Gemini Antigravity

```powershell
Copy-Item -Recurse .\dohwa-starter "$env:USERPROFILE\.gemini\config\skills\dohwa-starter"
```

늘 적용 규칙은 같은 파일을 `%USERPROFILE%\.gemini\GEMINI.md` 로 둡니다.

연결 도구 설정과 막혔을 때 볼 곳은 [install.md](skills/dohwa-starter/references/install.md), [other-tools.md](skills/dohwa-starter/references/other-tools.md) 에 있습니다. 한 장으로 보려면 [안내_한장.md](안내_한장.md).

## 폴더

```
skills/dohwa-starter/
  SKILL.md                      스킬 본문
  references/install.md         윈도우 설치 단계 · 설치 확인
  references/doc-style.md       문서 유형별 끝맺음 · 기호 · 단위 · PPT · 엑셀 규칙
  references/first-prompts.md   업무별 첫 사용 예시
  references/video.md           영상 제작 도구 · 순서 · 품질 기준
  references/other-tools.md     Codex · Antigravity 에 넣는 법
  scripts/check_setup.ps1       설치 상태 점검(읽기만)
  assets/                       설정 예시 · 늘 적용 규칙
docs/                           안내 사이트(GitHub Pages)
tools/build.py                  zip 과 사이트 딸린 파일 만들기
```

스킬을 고친 뒤에는 `python tools/build.py` 를 돌려 zip 과 사이트 파일을 맞춥니다.

## 지킬 것

- 사내 자료 · 발주처 자료 · 개인정보를 웹 검색어나 바깥 사이트에 넣지 않습니다.
- 키 · 비밀번호는 채팅에 붙여 넣지 않고 설정 파일에 본인이 직접 넣습니다.
- AI 가 만든 것은 검토용 초안입니다. 수치 · 법령 · 기준은 담당 기술자가 원문과 대조한 뒤 씁니다.
- 이 저장소에는 사업 자료 · 단가 · 키가 들어 있지 않습니다. 고쳐 올릴 때도 넣지 않습니다.

## 확인 범위

- 스킬 형식 검사와 점검 스크립트 실행은 윈도우 11 한 대에서 확인했습니다.
- `npx` 방식 연결 도구 실행, Codex · Antigravity 에서 스킬이 읽히는지는 아직 다른 PC 에서 시험하지 않았습니다. 안 되는 곳을 찾으면 Issue 로 알려 주세요.

## 라이선스

MIT
