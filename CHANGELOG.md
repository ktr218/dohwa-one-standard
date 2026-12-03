# 변경 이력

## 1.4.0 (2026-12-03)

장표(PPT) 스킬과 보고자료 양식 고르기.

- 장표 스킬 `dohwa-ppt` 0.1.0 추가 : 보고 유형 아홉 가지(착수 · 중간 · 최종 · 기술심의 · 도로관리심의 · 주민설명회 · 업무보고 · 공정보고 · 제안)의 장 구성, 양식형(A4 가로) · 디자인형(16:9) 두 스타일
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
