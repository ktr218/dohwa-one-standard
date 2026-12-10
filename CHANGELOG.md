# 변경 이력

## 1.6.1 (2026-12-10)

DOHWA ONE 사업비 확인 훅 (Claude Code).

- 저장소 이름을 `ktr218/dohwa-one-standard` 로 바꿈(옛 주소는 GitHub 가 넘겨 줌). 플러그인 · 마켓플레이스 이름도 `dohwa-one-standard`. 이미 설치했다면 마켓플레이스를 새 주소로 다시 등록. 입문 스킬 `dohwa-starter` 이름은 그대로
- `configs/claude-code/dohwa-one-gate/` : 답에 사업비 금액이 있는데 그 금액이 그 대화에서 DOHWA ONE 도구(`dohwa-one`)가 낸 값이 아니면 답을 막고 도구로 다시 계산하게 하는 훅
  - `dohwa_one_gate.py` : 도구 결과의 금액을 대화별로 적어 두고(PostToolUse) 마지막 답의 금액과 맞춰 봄(Stop). 억원 · 백만원으로 줄여 적은 값은 반올림 범위까지 통과, 도구로 계산한 값이 아니라고 밝힌 금액은 통과, 한 번 돌려보낸 뒤에는 막지 않음
  - `install.py` : 사용자 설정에 훅을 넣고 빼는 설치 도구 (기존 설정 유지 · 백업 · 다시 돌려도 한 번만)
  - `tests/test_gate.py` 자동 점검. Python 표준 라이브러리만

## 1.6.0 (2026-12-10)

보고자료 한글 틀 A · B · C 3형 다양화, 설계VE 별지 서식, 검토의견 점검표 추가.

- `dohwa-reporting` 0.3.0 :
  - 보고자료 한글(HWPX) 틀 7종을 A · B · C 3형(21개)으로 확장 : 업무보고(보고서형 · 한 장 보고형 · 표지형), 사업 요약(남색 막대 · 파랑 띠형 · 표지형), 월간 공정보고(전체형 · 한 장형 · 9칸 공정현황형), 검토보고(보고서형 · 붙임형 · 한 장 표 검토형), 조치계획 · 결과서(재원협의형 · 보완사항형 · 건설기술심의형), 회의록(기본형 · 한 장 표 양식 · 공동업무 착수 회의록), 협의자료(본문형 · 현장사진형 · 인허가 담당기관표)
  - 설계VE 별지 2종 추가(`ve4.hwpx` 설계의 경제성검토 조치내용 · `ve11.hwpx` 설계VE 제안의 설계반영결과 보고, 모두 A4 가로). 회사 보고자료 양식을 따르며 기존 A형 7개 파일 이름과 바이트는 그대로 유지
  - 검토의견 점검표 추가 : `assets/review_types.json`, `scripts/review_check.py`(단계 · 분야 · 시설별 개조식 점검표 생성, 표준 라이브러리만), `references/review-comments.md`(심의 · 검토 단계별 조치서 틀 대응과 조치 유형 안내)
  - `assets/forms.json` 모든 항목에 `kind` · `variant` · `variant_name` · `when` 메타데이터를 추가하고 `tests/test_forms.py` · `tests/test_review_check.py` 자동 점검 확장
  - 맨 위 제목 모양 8가지(`heads.hwpx` 견본, `--head` 로 골라 다시 만듦)
  - 표지 틀 13종(세로 · 가로 · A3 도면 · 책등 · 라벨 · CD) 추가(`assets/covers/*.hwpx` · `assets/covers.json` · `references/covers.md`, `make_forms.py --covers` 지원)
  - 성과품 본문 서식 틀 추가 : `dohwa-quantity-cost` 0.2.0 엑셀 틀 3종(`quantity.xlsx` · `estimate.xlsx` · `unitprice.xlsx`, `make_sheets.py` · `references/sheets.md`)과 `dohwa-reporting` 한글 본문 틀 8종(`divider_v` · `divider_h` · `spec_desc` · `estimate_cover` · `toc_report` · `toc_qty` · `calc_hyd` · `calc_struct`, `deliverables.json` · `references/deliverables.md`)

## 1.5.0 (2026-12-03)

회사 양식으로 맞춘 보고자료 한글(HWPX) 틀과 장표 틀. 출력용이라 모두 A4.

- `dohwa-reporting` 0.2.0 : 보고자료 틀 일곱 개 추가(`skills/dohwa-reporting/assets/forms/`) : 업무 · 현안보고, 요약보고, 공정보고(월간), 검토보고, 검토의견 조치계획 · 조치결과, 회의록, 협의자료
  - 회사 보고자료 양식을 따름 : A4 세로(조치결과서만 가로), 결재란 없음, 로마 숫자 막대, □ → ○ → - → ※, 휴먼명조 · HY헤드라인M · 한양중고딕, 회색 머리 줄의 열린 표
  - `assets/forms.json` + `scripts/make_forms.py`(Python 표준 라이브러리만)로 다시 만든다. 같은 입력이면 같은 바이트
- `dohwa-ppt` 0.2.0 : 회사 장표 양식의 뼈대(로마 숫자 머리 블록 · 장별 색 · 「1.1」 소제목 탭 · 바닥 · 표지 · 목차)를 그대로 두고 질감을 정리
  - 양식형 · 디자인형 모두 A4 가로(27.5×19.05cm). 16:9 는 없앰. 디자인형은 같은 뼈대의 발표 · 출력 겸용판(글씨 크게 · 글 적게 · 간지)
  - 흑백 인쇄에서도 구분되는 색, 가장 작은 글씨 9pt, 쪽 끝 5mm 안 비움
  - 블록을 실제 높이로 쌓음(표 아래 빈 공간 없앰), 글 분량은 보이는 글만 셈, `"only"` 키로 한 스타일에만 넣는 장, 본문 1장짜리 장은 간지 없음
  - `check_deck.py` : 마스터가 여러 벌 · 마스터에 남은 글 · 그라데이션 · 인사말 끝 장 · 16:9 쪽 크기를 지적, `[확인 필요]` 위치를 셈
- 확인 범위 : 장표는 PowerPoint 에서 열어 겹침 · 넘침을 봄(일부 장). 한글 틀은 그림으로만 봄 — 한글 프로그램에서 연 모양 · 종이 인쇄는 확인하지 못함

## 1.4.0 (2026-12-03)

장표(PPT) 스킬과 보고자료 양식 고르기.

- 장표 스킬 `dohwa-ppt` 0.1.0 추가 : 보고 유형 아홉 가지(착수 · 중간 · 최종 · 기술심의 · 도로관리심의 · 주민설명회 · 업무보고 · 공정보고 · 제안)의 장 구성, 양식형(A4 가로) · 디자인형(16:9) 두 스타일(1.5.0 에서 둘 다 A4 로 바꿈)
- 빈 템플릿 18개와 장표 패턴 모음 2개(`skills/dohwa-ppt/assets/templates/`), 패턴을 한눈에 보는 그림 2장
- 내용 파일(JSON)로 장표를 만드는 `make_deck.py`, 기존 장표에서 정리할 곳을 찾는 `check_deck.py`(읽기만)
- `dohwa-reporting` 에 보고자료 양식 고르기(`references/report-forms.md`) 추가
- 템플릿은 LibreOffice 로 바꾼 그림으로만 확인함. PowerPoint 에서 연 모양은 확인하지 못함

## 1.3.0 (2026-12-03)

스킬을 한 저장소에 모은 올인원 구성.

- 실무 어투 스킬 `civil-engineer-tone` 2.5.0 을 포함(원본 저장소의 사본, 그 스킬의 시험도 함께)
- 직무별 스킬 6종 초안(0.1.0) 추가 : `dohwa-pm` · `dohwa-design-review` · `dohwa-quantity-cost` · `dohwa-reporting` · `dohwa-qa` · `dohwa-dev-support`
- 빌드가 스킬마다 zip 을 만들고, 전체를 `dohwa-one-standard-skills.zip` 하나로도 묶음
- 직무별 스킬은 실제 업무 자료로 시험하지 않은 초안임

## 1.2.0 (2026-12-03)

DOHWA ONE Standard 시리즈로 이름을 정하고 저장소를 표준 구조로 재편.

- 폴더 구조 : `onboarding/` · `configs/` · `skills/` · `scripts/` · `policies/` · `examples/` · `tests/`
- 설정 예시 원본을 `configs/` 로 옮김(스킬 안 `assets/` 와 사이트의 파일은 빌드가 만드는 사본)
- 정책 초안 추가 : 보안 · 품질 기준, 외부 도구 설치 전 검토, AI 도구 · 모델 목록, 변경 검토 · 배포 · 되돌리기
- 온보딩 FAQ, 스킬 틀(`skills/SKILL_TEMPLATE.md`), 직무별 스킬 후보 목록 추가
- 자동 시험 추가 : 스킬 형식, 설정 문법, 사본 일치, 판 번호 일치, 키 · 개인 경로 유입 검사
- 설치 안내에 「설치 전 검토」 단계와 판 고정 방법 추가
- 한 장 안내를 `onboarding/quickstart.md` 로, 빌드 도구를 `scripts/build.py` 로 옮김

## 1.1.0 (2026-12-03)

- 영상 제작 안내 추가(Higgsfield 커넥터 · ffmpeg · PowerPoint 내보내기 · 만드는 순서 · 품질 기준)
- 표기를 Claude Desktop 기준으로 정리하고 터미널용 명령을 덜어 냄
- 점검 스크립트가 ffmpeg 설치 여부를 봄

## 1.0.0 (2026-12-03)

- 입문 세팅 스킬 `dohwa-starter` 첫 판 : 설치 점검 · 안내, 실무 문서 규칙, 업무별 첫 사용 예시
- GPT Codex · Gemini Antigravity 용 스킬 위치 · 늘 적용 규칙 · 연결 도구 설정 예시
- 안내 사이트(GitHub Pages)
