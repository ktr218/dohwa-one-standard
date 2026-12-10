# Skills

DOHWA ONE Standard 의 스킬 목록이다. 스킬 하나는 폴더 하나이고, 어느 AI 도구에서나 같은 폴더를 쓴다.

| 스킬 | 직무 | 하는 일 | 판 | 상태 |
|---|---|---|---|---|
| [dohwa-starter](dohwa-starter/SKILL.md) | 공통 | 설치 점검 · 안내, 실무 문서 규칙, 첫 사용 예시, 영상 제작 안내 | 1.3.0 | 한 PC 에서 확인 |
| [civil-engineer-tone](civil-engineer-tone/SKILL.md) | 공통 | 보고서 · 장표 · 검토의견 · 조치계획 · 공문의 어투 · 용어 · 표기 작성 · 윤문 · 점검 | 2.5.0 | 원본 저장소에서 시험 |
| [dohwa-ppt](dohwa-ppt/SKILL.md) | 공통 | 장표(PPT) 만들기 · 정리 : 보고 유형 9가지 장 구성, 회사 양식 뼈대의 A4 템플릿 18개, 장표 점검 | 0.2.0 | 초안 |
| [dohwa-pm](dohwa-pm/SKILL.md) | PM | 과업 범위 정리, 업무계획 · 공정표, 공정보고, 외주 관리, 회의록, 조치사항 추적 | 0.1.0 | 초안 |
| [dohwa-design-review](dohwa-design-review/SKILL.md) | 설계 | 설계기준 검토, 계산서 검산, 수리계산 초안, 도면 · 계산서 대조, GIS 기초 처리 | 0.1.0 | 초안 |
| [dohwa-quantity-cost](dohwa-quantity-cost/SKILL.md) | 수량 · 내역 | 내역서 검산, 수량산출서 검토, 문서 간 수량 대조, 변경 전후 비교, 수량산출서 · 설계예산서 · 일위대가 엑셀 틀 3종 | 0.2.0 | 초안 |
| [dohwa-reporting](dohwa-reporting/SKILL.md) | 보고서 | 목차 구성, 장 초안(HWPX), 표 · 본문 정합성, 보고자료 한글 틀 23개(A · B · C 3형 · 설계VE 별지), 표지 틀 13종, 성과품 본문 서식 틀 8종(간지 · 설계설명서 · 예산서 본문 갑지 · 목차 · 계산서 앞장), 심의 · 검토의견 점검표 | 0.3.0 | 초안 |
| [dohwa-qa](dohwa-qa/SKILL.md) | 품질관리 | 성과품 체크리스트, 출처 검증, 변경이력, 납품 파일 점검 | 0.1.0 | 초안 |
| [dohwa-dev-support](dohwa-dev-support/SKILL.md) | 개발지원 | 요구사항 정리, 코드 검토, 시험, 배포 문서, 저장소 관리 | 0.1.0 | 초안 |

## 상태의 뜻

- 초안 : 형식 검사만 통과했다. 실제 업무 자료로 시험하지 않았고 관리자도 정해지지 않았다. 쓰면서 고칠 것을 전제로 한다.
- 한 PC 에서 확인 : 만든 사람 PC 에서 돌려 보았다. 다른 PC 에서는 시험하지 않았다.

## 서로 맡는 일

- 문서 형식(HWPX · 기호 · 단위)은 `dohwa-starter`, 문장의 어투 · 용어는 `civil-engineer-tone` 이 맡는다. 직무별 스킬은 이를 되풀이해 적지 않고 따른다.
- 장표(PPT)의 틀 · 장 구성은 `dohwa-ppt`, 한글 보고자료의 종류 · 기본 구성은 `dohwa-reporting` 의 `references/report-forms.md` 가 맡는다.
- 설계 내용은 `dohwa-design-review`, 내역은 `dohwa-quantity-cost`, 보고서 구조 · 정합성은 `dohwa-reporting` 이 맡고, `dohwa-qa` 는 납품 전에 빠진 점검이 없는지 모아서 본다.

## civil-engineer-tone 사본

[원본 저장소](https://github.com/ktr218/civil-engineer-tone)의 `skills/civil-engineer-tone` 을 그대로 가져온 것이다. 고칠 때는 원본에서 고치고 여기로 다시 가져온다. 여기서 직접 고치면 두 곳이 어긋난다.

## 새 스킬

[SKILL_TEMPLATE.md](SKILL_TEMPLATE.md) 를 따르고, 목적 · 적용 범위 · 입력자료 · 수행절차 · 결과물 형식 · 검증 기준 · 금지사항 · 판 · 관리자를 적는다.
