# 설치 안내 (윈도우 11 기준)

차례

- 0. 시작 전에
- 1. 꼭 필요한 것 : Claude 앱 · Node.js · Git · 한글 문서 도구 · 법령 도구 · GitHub CLI
- 2. 연결 도구(MCP) 설정 넣는 법
- 3. 있으면 좋은 것 : 토지 조회 · 브라우저
- 4. 고급 : QGIS · 한글 COM · Chrome DevTools
- 5. 설치 확인
- 6. 자주 막히는 곳

## 0. 시작 전에

- 회사 PC 는 보안 프로그램이 새 실행 파일을 막거나 격리할 수 있다. 막히면 억지로 풀지 말고 전산 담당자에게 허용을 요청한다.
- 아래 명령은 PowerShell(시작 메뉴에서 「PowerShell」 검색)에 한 줄씩 붙여 넣는다.
- `winget` 은 윈도우 11 에 들어 있는 설치 도구다. 막혀 있으면 각 프로그램의 공식 누리집에서 설치 파일을 받는다.
- C: 드라이브 여유가 적으면 큰 자료(도면 · 수집 자료)는 다른 드라이브에 둔다.

## 1. 꼭 필요한 것

### 1-1. Claude 데스크톱 앱

- claude.com/download 에서 받아 설치하고 회사에서 받은 계정으로 로그인한다.
- PPT(pptx) · 엑셀(xlsx) · 워드(docx) · PDF 스킬은 앱에 들어 있다. 따로 깔 것이 없다. 설정의 스킬(기능) 목록에서 켜져 있는지만 본다.
- 파일을 다루는 일은 앱의 Cowork 또는 Code 탭에서 작업 폴더를 고른 뒤 시킨다.

### 1-2. Node.js 와 Git

연결 도구 대부분이 Node.js 로 돈다. LTS(장기 지원) 판을 깐다.

```powershell
winget install OpenJS.NodeJS.LTS
```

```powershell
winget install Git.Git
```

설치 뒤 PowerShell 을 새로 열고 확인한다.

```powershell
node -v
```

v20.19 이상이면 된다(법령 도구가 이 판 이상을 요구).

### 1-3. 한글 문서 읽기 — kordoc

HWP · HWPX · PDF · XLSX · DOCX 를 읽어 본문과 표를 뽑는다. 과업지시서 · 기존 보고서 · 공문을 읽힐 때 쓴다. 설정은 2절의 `kordoc` 항목.

### 1-4. HWPX 만들기 · 고치기 — hwp-file (hwp-mcp)

한글 프로그램 없이 HWPX 문서를 만들고 문단 · 표 · 그림을 고친다. 설정은 2절의 `hwp-file` 항목.

- HWP(옛 형식)는 읽기만 하고, 고칠 때는 한글에서 「다른 이름으로 저장 → HWPX」 로 바꾼 사본을 쓴다.
- 고친 뒤에는 한글에서 열어 줄 나눔 · 쪽 넘김을 눈으로 확인한다.

### 1-5. 법령 조회 — korean-law-mcp

법제처 자료로 법령 · 시행령 · 시행규칙 · 행정규칙 · 자치법규 · 판례를 찾고 조문을 읽는다.

- 법제처 국가법령정보 공동활용(open.law.go.kr)에서 Open API 사용 신청을 하고, 본인 아이디(OC 값)를 받는다. 신청 · 승인은 본인이 한다.
- 받은 값은 2절 설정의 `LAW_OC` 자리에 본인이 직접 넣는다. 채팅에 붙여 넣지 않는다.

### 1-6. GitHub CLI

```powershell
winget install GitHub.cli
```

```powershell
gh auth login
```

`gh auth login` 은 브라우저가 열리면 본인 계정으로 로그인한다. 회사 저장소는 초대받은 계정이어야 보인다. 저장소를 쓰지 않는 사람은 이 단계를 건너뛰어도 된다.

## 2. 연결 도구(MCP) 설정 넣는 법

MCP 는 Claude 에 붙이는 연결 도구다. 설정 파일에 「이름 + 실행 명령」 을 적어 두면 앱이 켜질 때 함께 뜬다.

1. Claude 앱 → 설정 → 개발자(Developer) → 「구성 편집(Edit Config)」 을 누르면 `claude_desktop_config.json` 이 있는 폴더가 열린다. (메뉴 이름은 앱 판에 따라 조금 다를 수 있다.)
2. 그 파일을 먼저 복사해 둔다(예 : `claude_desktop_config.backup.json`).
3. 메모장으로 열어 `assets/mcp_config_example.json` 의 `mcpServers` 안 항목 가운데 쓸 것만 옮겨 적는다. 이미 `mcpServers` 가 있으면 그 안에 항목만 더한다.
4. `LAW_OC` 같은 빈 값은 본인 것으로 채운다.
5. 저장하고 앱을 완전히 끈 뒤(작업 표시줄 트레이 아이콘에서 종료) 다시 켠다.

Claude Code(터미널)를 쓰는 사람은 같은 내용을 명령으로 넣을 수 있다.

```powershell
claude mcp add --scope user kordoc -- cmd /c npx -y -p kordoc kordoc-mcp
```

```powershell
claude mcp add --scope user hwp-file -- cmd /c npx -y hwp-mcp
```

```powershell
claude mcp add --scope user korean-law-mcp --env LAW_OC=본인값 -- cmd /c npx -y korean-law-mcp
```

같은 이름을 두 곳(앱 설정과 Claude Code 설정)에 넣지 않는다. 도구가 겹쳐 뜬다.

`npx` 는 처음 실행할 때 인터넷에서 해당 패키지를 받아 온다. 사내 정책상 미리 받아 두어야 하면 `npm install -g kordoc hwp-mcp korean-law-mcp` 로 깔고, 설정의 명령을 설치된 실행 이름으로 바꾼다.

출처(직접 확인할 때)

- kordoc : github.com/chrisryugj/kordoc (MIT)
- hwp-mcp : github.com/treesoop/hwp-mcp (MIT)
- korean-law-mcp : github.com/chrisryugj/korean-law-mcp (MIT)

## 3. 있으면 좋은 것

### 3-1. 토지 조회 — korean-land-mcp

주소 · 지번으로 용도지역, 도시계획시설, 다른 법령에 따른 지정 사항을 본다. 용지 · 인허가 사전 검토에 쓴다.

- npm 에 올라 있지 않아 저장소(github.com/UrbanWatcherKr/korean-land-mcp)에서 받아 그 안내문대로 빌드한다.
- 브이월드(vworld.kr) 오픈 API 인증키가 필요하다. 본인이 발급받아 설정의 `VWORLD_API_KEY` 자리에 넣는다.
- 결과는 참고용이다. 인허가 판단은 토지이용계획확인서 등 공식 서류로 확인한다.

### 3-2. 브라우저

- 앱 내장 브라우저는 따로 깔 것이 없다. 「이 누리집에서 고시 찾아 줘」 처럼 시키면 된다.
- Claude in Chrome 은 크롬 확장 프로그램이다. 본인이 로그인해 둔 사이트를 Claude 가 대신 볼 때 쓴다. 사내 그룹웨어처럼 민감한 화면은 맡기기 전에 무엇을 누를지 먼저 확인한다.

## 4. 고급 (필요한 사람만)

### 4-1. QGIS MCP

QGIS 를 Claude 가 조작한다(레이어 추가 · 처리 도구 실행 · 지도 출력). QGIS 와 Python 관리 도구 uv 가 필요하고, QGIS 안에 플러그인을 깔아 서버를 켜 두어야 붙는다. 저장소 github.com/jjsantos01/qgis_mcp 의 안내문을 따른다.

### 4-2. 한글 COM 연결

켜 둔 한글 프로그램을 직접 조작한다(HWP → HWPX 일괄 변환, PDF 내보내기 등). 한글이 깔려 있어야 한다.

- 처음 문서를 열 때 한글이 「접근 허용」 보안 창을 띄운다. 사람이 눌러 주어야 넘어간다. Claude 가 멈춘 것처럼 보이면 화면에 그 창이 떠 있는지 본다.
- 입문자는 1-4 의 hwp-file 로 충분하다.

### 4-3. Chrome DevTools MCP

웹 화면 점검 · 성능 측정용이다. 웹 개발을 하는 사람만 깐다.

```powershell
claude mcp add --scope user chrome-devtools -- cmd /c npx -y chrome-devtools-mcp --isolated
```

## 5. 설치 확인

스킬 폴더의 점검 스크립트를 돌린다. 읽기만 하고 아무것도 고치지 않는다.

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\check_setup.ps1
```

그다음 Claude 에게 한 줄씩 시켜 본다.

- 「연결된 도구 목록 보여 줘」 → kordoc · hwp-file · korean-law-mcp 가 보이면 됨
- 「수도법 제3조 찾아서 정의 조문 요약해 줘」 → 조문과 시행일이 나오면 법령 도구 정상
- 「이 폴더의 HWPX 파일 하나 읽고 목차만 뽑아 줘」 → 목차가 나오면 문서 도구 정상

## 6. 자주 막히는 곳

- 설정을 넣었는데 도구가 안 보임 → 앱을 창만 닫지 말고 트레이에서 완전히 종료한 뒤 다시 켠다. JSON 쉼표 · 따옴표가 틀리면 전체가 안 뜬다.
- `npx` 를 찾을 수 없음 → Node.js 설치 뒤 PowerShell · 앱을 새로 연다. 그래도 안 되면 설정의 명령을 `cmd`, 인자를 `/c npx ...` 형태로 둔다(예시 파일이 이 형태).
- 법령 도구가 인증 오류 → `LAW_OC` 값, 법제처 신청 승인 여부를 확인한다.
- 한글 파일 이름 · 경로가 깨짐 → 경로가 아주 길거나 특수문자가 있으면 짧은 영문 폴더로 사본을 옮겨 작업한다.
- 보안 프로그램이 실행을 막음 → 전산 담당자에게 허용 요청. 우회하지 않는다.
