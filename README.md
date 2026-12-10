# DOHWA ONE Standard

엔지니어링 실무자가 AI 도구를 같은 설정 · 같은 스킬 · 같은 기준으로 쓰기 위한 표준 묶음입니다. 개인이 익힌 사용법을 누구나 받아 쓸 수 있는 공통 자산으로 옮기는 것이 목적입니다. Claude Desktop 을 기준으로 하고 GPT Codex · Gemini Antigravity 에서도 같은 폴더를 씁니다.

> ## 가장 쉬운 시작 (30분)
>
> 1. **[안내 사이트 열기](https://ktr218.github.io/dohwa-one-standard/)** → **스킬 받기 (zip)**
> 2. Claude Desktop 설정의 스킬 올리기에서 받은 zip 을 고릅니다.
> 3. 채팅창에 `도화 입문 세팅 점검해 줘` 라고 보냅니다.
>
> AI 가 내 PC 를 점검해 표로 보여 주고, 빠진 도구를 한 단계씩 안내합니다. 점검은 읽기만 하고 PC 를 고치지 않습니다.

도화엔지니어링 실무를 참고해 만든 초안입니다. 회사가 공식 배포하거나 승인한 자료가 아니며, 정책 문서의 담당자 · 승인 칸은 비어 있습니다.

## 스킬 (올인원)

| 스킬 | 직무 | 하는 일 | 상태 |
|---|---|---|---|
| [dohwa-starter](skills/dohwa-starter/SKILL.md) | 공통 | 설치 점검 · 안내, 실무 문서 규칙, 첫 사용 예시, 영상 제작 안내 | 1.3.0 |
| [civil-engineer-tone](skills/civil-engineer-tone/SKILL.md) | 공통 | 보고서 · 검토의견 · 조치계획 · 공문의 어투 · 용어 · 표기 | 2.5.0 ([원본](https://github.com/ktr218/civil-engineer-tone)) |
| [dohwa-ppt](skills/dohwa-ppt/SKILL.md) | 공통 | 장표(PPT) : 보고 유형 9가지 장 구성, 회사 양식 뼈대의 A4 템플릿(양식형 · 디자인형), 기존 장표 정리 | 초안 0.2.0 |
| [dohwa-pm](skills/dohwa-pm/SKILL.md) | PM | 과업 범위, 공정표 · 공정보고, 회의록, 조치사항 추적 | 초안 0.1.0 |
| [dohwa-design-review](skills/dohwa-design-review/SKILL.md) | 설계 | 설계기준 검토, 계산서 검산, 도면 대조, GIS | 초안 0.1.0 |
| [dohwa-quantity-cost](skills/dohwa-quantity-cost/SKILL.md) | 수량 · 내역 | 내역서 검산, 수량 대조, 불일치 탐지, 수량산출서 · 설계예산서 · 일위대가 엑셀 틀 3종 | 초안 0.2.0 |
| [dohwa-reporting](skills/dohwa-reporting/SKILL.md) | 보고서 | 목차, 장 초안, 표 · 본문 정합성, 보고자료 한글 틀 23개(A · B · C 3형 · 설계VE 별지), 표지 틀 13종, 성과품 본문 서식 틀 8종(간지 · 설계설명서 · 예산서 본문 갑지 · 목차 · 계산서 앞장), 심의 · 검토의견 점검표 | 초안 0.3.0 |
| [dohwa-qa](skills/dohwa-qa/SKILL.md) | 품질관리 | 성과품 체크리스트, 출처 검증, 변경이력 | 초안 0.1.0 |
| [dohwa-dev-support](skills/dohwa-dev-support/SKILL.md) | 개발지원 | 요구사항, 코드 검토, 시험, 배포 문서 | 초안 0.1.0 |

직무별 6종과 장표 스킬은 형식 검사만 통과한 초안입니다. 실제 업무 자료로 시험하지 않았습니다.

받는 법

- 하나씩 : `https://ktr218.github.io/dohwa-one-standard/<스킬 이름>-skill.zip` 을 받아 Claude Desktop 설정의 스킬 올리기에서 고릅니다.
- 한꺼번에 : [dohwa-one-standard-skills.zip](https://ktr218.github.io/dohwa-one-standard/dohwa-one-standard-skills.zip) 을 받아 스킬 폴더(`%USERPROFILE%\.claude\skills\` 등)에 풉니다. 스킬 폴더 9개가 나옵니다.

## 장표 템플릿 고르기

`skills/dohwa-ppt/assets/templates/` 에 바로 열어 쓰는 파일이 있습니다. 이름은 `<유형>_<스타일>.pptx` 입니다.

| 유형 | 양식형(A4 가로, 인쇄 배포용) | 디자인형(A4 가로, 발표 · 출력 겸용) |
|---|---|---|
| 착수보고 | [kickoff_form](skills/dohwa-ppt/assets/templates/kickoff_form.pptx) | [kickoff_design](skills/dohwa-ppt/assets/templates/kickoff_design.pptx) |
| 중간보고 | [interim_form](skills/dohwa-ppt/assets/templates/interim_form.pptx) | [interim_design](skills/dohwa-ppt/assets/templates/interim_design.pptx) |
| 최종보고 | [final_form](skills/dohwa-ppt/assets/templates/final_form.pptx) | [final_design](skills/dohwa-ppt/assets/templates/final_design.pptx) |
| 기술심의 · 자문 | [review_form](skills/dohwa-ppt/assets/templates/review_form.pptx) | [review_design](skills/dohwa-ppt/assets/templates/review_design.pptx) |
| 도로관리심의 | [road_form](skills/dohwa-ppt/assets/templates/road_form.pptx) | [road_design](skills/dohwa-ppt/assets/templates/road_design.pptx) |
| 주민설명회 | [resident_form](skills/dohwa-ppt/assets/templates/resident_form.pptx) | [resident_design](skills/dohwa-ppt/assets/templates/resident_design.pptx) |
| 업무 · 현안보고 | [brief_form](skills/dohwa-ppt/assets/templates/brief_form.pptx) | [brief_design](skills/dohwa-ppt/assets/templates/brief_design.pptx) |
| 공정보고 | [progress_form](skills/dohwa-ppt/assets/templates/progress_form.pptx) | [progress_design](skills/dohwa-ppt/assets/templates/progress_design.pptx) |
| 제안 · 사업설명 | [proposal_form](skills/dohwa-ppt/assets/templates/proposal_form.pptx) | [proposal_design](skills/dohwa-ppt/assets/templates/proposal_design.pptx) |
| 장표 패턴 15가지 | [patterns_form](skills/dohwa-ppt/assets/templates/patterns_form.pptx) | [patterns_design](skills/dohwa-ppt/assets/templates/patterns_design.pptx) |

양식형 패턴

![양식형 장표 패턴](skills/dohwa-ppt/assets/catalog/patterns_form.png)

디자인형 패턴

![디자인형 장표 패턴](skills/dohwa-ppt/assets/catalog/patterns_design.png)

- 유형별 장 구성 : [deck-types.md](skills/dohwa-ppt/references/deck-types.md) · 회사 장표의 틀과 정리할 것 : [house-style.md](skills/dohwa-ppt/references/house-style.md)
- 한글 문서로 내는 보고자료는 [보고자료 양식 고르기](skills/dohwa-reporting/references/report-forms.md)
- 두 스타일 모두 회사 장표 양식의 뼈대를 따르고 A4 로 출력합니다. PowerPoint 에서 일부 장을 열어 확인했고, 종이 인쇄는 확인하지 못했습니다.

### 보고자료 틀

한글(HWPX)로 내는 보고자료의 뼈대입니다. 회사 보고자료 양식을 따라 7종 × A · B · C 3형(21개)과 설계VE 별지 2종을 `skills/dohwa-reporting/assets/forms/` 에 두었습니다. 발주처 서식이 정해진 자료는 그 서식을 씁니다.

| 자료 | A형 (기본) | B형 | C형 |
|---|---|---|---|
| 업무보고 · 현안보고 | [brief](skills/dohwa-reporting/assets/forms/brief.hwpx) 보고서형 | [brief_b](skills/dohwa-reporting/assets/forms/brief_b.hwpx) 한 장 보고형 | [brief_c](skills/dohwa-reporting/assets/forms/brief_c.hwpx) 표지 + 본문형 |
| 요약보고 | [summary](skills/dohwa-reporting/assets/forms/summary.hwpx) 남색 막대 | [summary_b](skills/dohwa-reporting/assets/forms/summary_b.hwpx) 파랑 띠형 | [summary_c](skills/dohwa-reporting/assets/forms/summary_c.hwpx) 표지형 |
| 공정보고(월간) | [progress](skills/dohwa-reporting/assets/forms/progress.hwpx) 표지 + 전체 | [progress_b](skills/dohwa-reporting/assets/forms/progress_b.hwpx) 한 장형 | [progress_c](skills/dohwa-reporting/assets/forms/progress_c.hwpx) 9칸 공정현황형 |
| 검토보고 · 검토서 | [review](skills/dohwa-reporting/assets/forms/review.hwpx) Ⅰ 막대 보고서형 | [review_b](skills/dohwa-reporting/assets/forms/review_b.hwpx) 붙임형 | [review_c](skills/dohwa-reporting/assets/forms/review_c.hwpx) 한 장 표 검토형(가로) |
| 검토의견 조치계획 · 결과 | [action](skills/dohwa-reporting/assets/forms/action.hwpx) 재원협의형(가로) | [action_b](skills/dohwa-reporting/assets/forms/action_b.hwpx) 보완사항형 | [action_c](skills/dohwa-reporting/assets/forms/action_c.hwpx) 건설기술심의형(가로) |
| 회의록 | [minutes](skills/dohwa-reporting/assets/forms/minutes.hwpx) 머리 항목 + 표 | [minutes_b](skills/dohwa-reporting/assets/forms/minutes_b.hwpx) 한 장 표 양식 | [minutes_c](skills/dohwa-reporting/assets/forms/minutes_c.hwpx) 공동업무 착수 회의록 |
| 협의자료 | [consult](skills/dohwa-reporting/assets/forms/consult.hwpx) Ⅰ 막대 본문형 | [consult_b](skills/dohwa-reporting/assets/forms/consult_b.hwpx) 현장사진형 | [consult_c](skills/dohwa-reporting/assets/forms/consult_c.hwpx) 인허가 담당기관표(가로) |
| 설계VE 별지(가로) | [ve4](skills/dohwa-reporting/assets/forms/ve4.hwpx) 별지 제4호 서식 | [ve11](skills/dohwa-reporting/assets/forms/ve11.hwpx) 별지 제11호 서식 | - |

- 심의 · 검토 단계별 조치서 틀 대응과 검토의견 점검표 안내 : [review-comments.md](skills/dohwa-reporting/references/review-comments.md)
- 성과품 · 도면 · 책등 · 라벨 · CD 표지 틀 13종(`skills/dohwa-reporting/assets/covers/`) 안내 : [covers.md](skills/dohwa-reporting/references/covers.md)
- 성과품 본문 서식 한글 틀 8종(`skills/dohwa-reporting/assets/deliverables/`) 안내 : [deliverables.md](skills/dohwa-reporting/references/deliverables.md)
- 수량산출서 · 설계예산서 · 일위대가 엑셀 틀 3종(`skills/dohwa-quantity-cost/assets/sheets/`) 안내 : [sheets.md](skills/dohwa-quantity-cost/references/sheets.md)
- 틀은 한글 프로그램에서 연 모양을 모두 확인하지는 못했습니다.

## 폴더

```
onboarding/    처음 쓰는 사람용 한 장 안내와 FAQ
configs/       AI 도구별 설정 예시 원본 (claude · codex · antigravity)
skills/        스킬. 폴더 하나가 스킬 하나
scripts/       빌드 도구
policies/      보안 · 외부 도구 검토 · 도구 목록 · 변경 관리 (초안)
examples/      업무별 예시 안내
tests/         저장소 자동 점검
docs/          안내 사이트 (GitHub Pages)
CHANGELOG.md   변경 이력
```

## 처음 쓰는 사람

- [한 장 안내](onboarding/quickstart.md) : 설치부터 첫 사용까지
- [FAQ](onboarding/faq.md) : 자주 막히는 곳
- [설치 자세히](skills/dohwa-starter/references/install.md) · [Codex · Antigravity](skills/dohwa-starter/references/other-tools.md) · [영상 제작](skills/dohwa-starter/references/video.md)

## 도구 묶음

| 구분 | 도구 | 하는 일 |
|---|---|---|
| 꼭 필요 | [kordoc](https://github.com/chrisryugj/kordoc) | HWP · HWPX · PDF 읽기 |
| 꼭 필요 | [hwp-mcp](https://github.com/treesoop/hwp-mcp) (hwp-file) | HWPX 만들기 · 고치기 |
| 꼭 필요 | [korean-law-mcp](https://github.com/chrisryugj/korean-law-mcp) | 법령 · 조례 · 판례 조회 |
| 꼭 필요 | GitHub CLI | 저장소 받기 · 올리기 |
| 있으면 좋음 | [korean-land-mcp](https://github.com/UrbanWatcherKr/korean-land-mcp) | 필지 용도지역 · 도시계획시설 조회 |
| 있으면 좋음 | [Higgsfield](https://higgsfield.ai/mcp) 커넥터 · ffmpeg | 홍보 · 시연 영상(실사 컷 · 내레이션 · 편집) |
| 있으면 좋음 | 브라우저 | 웹 자료 조사 |
| 고급 | [QGIS MCP](https://github.com/jjsantos01/qgis_mcp) | QGIS 조작 |
| 고급 | 한글 COM 연결 | 켜 둔 한글 프로그램 조작 |

PPT · 엑셀 · 워드 · PDF 는 Claude Desktop 에 들어 있는 스킬을 그대로 씁니다. 각 도구는 만든 분들의 것이며, 이 저장소는 설치 안내와 설정 예시만 담습니다. 외부 도구는 아직 모두 「검토 전」 상태입니다. 사내에 배포하기 전에 [설치 전 검토](policies/tool-review.md)를 거칩니다.

## 문서 규칙 요약

- 보고서 파일은 HWPX. HWP 는 HWPX 로 저장한 사본으로 작업
- 기호 □ → ○ → - → · , 보충 ※ , 결과 ⇨. 굵게 · ### · 이모지 없음
- 숫자와 단위 붙여 쓰기(12,000㎥/일 · D600mm · L=3.2km), 이상 · 이하는 띄움, 넓이는 ㎢
- 받지 않은 값은 지어내지 않고 [확인 필요]
- 문서 유형(보고서 · 검토의견 · 조치계획 · 공문)에 맞는 끝맺음 한 가지만
- 회사 양식 · 기존 성과품이 있으면 칸 단위까지 그대로

## 기준과 절차

| 문서 | 내용 |
|---|---|
| [보안 · 품질 기준](policies/security.md) | 계정 · 자료 반출 · 인증정보 · 접근 권한 · 결과 검증 · 위험 작업 |
| [외부 도구 설치 전 검토](policies/tool-review.md) | 확인할 것 7가지, 판 고정, 검토 기록 표 |
| [AI 도구 · 모델 목록](policies/approved-tools.md) | 도구 · 모델 · 승인 상태(지금은 비어 있음) |
| [변경 검토 · 배포 · 되돌리기](policies/change-management.md) | 바꾸는 차례, 판 번호, 되돌리는 법, 장애 대응 |

## 고치는 사람

```
python scripts/build.py                        설정 사본 · zip 맞추기
python -m unittest discover -s tests -v        저장소 점검
```

- 설정 예시는 `configs/` 가 원본입니다. 스킬 안 `assets/` 와 `docs/` 의 사본은 직접 고치지 않습니다.
- 새 스킬은 [스킬 틀](skills/SKILL_TEMPLATE.md)을 따릅니다.
- 사업 자료 · 단가 · 사람 이름 · 키 · 개인 경로를 넣지 않습니다.
- 올리기 전에 [변경 관리](policies/change-management.md)의 차례를 지킵니다.

## 확인 범위

- 스킬 형식 검사, 점검 스크립트 실행, 저장소 자동 점검은 윈도우 11 한 대에서 확인했습니다.
- 직무별 스킬 6종과 장표 스킬은 실제 업무 자료로 시험하지 않은 초안입니다. 관리자도 정해지지 않았습니다.
- 장표 템플릿은 PowerPoint 에서 일부 장을 열어 겹침 · 넘침을 보았고, AI 가 이 스킬로 보고 자료 세 건을 만들어 본 결과로 결함을 고쳤습니다. 종이 인쇄는 확인하지 못했습니다.
- 한글 보고자료 틀은 그림으로만 보았습니다. 한글 프로그램에서 연 모양은 확인하지 못했습니다.
- `npx` 방식 연결 도구 실행, Higgsfield 연결 절차, Codex · Antigravity 에서 스킬이 읽히는지는 아직 다른 PC 에서 시험하지 않았습니다. 안 되는 곳을 찾으면 Issue 로 알려 주세요.
- 윈도우만 다룹니다. 다른 OS 의 설치 절차는 없습니다.

## 라이선스

MIT
