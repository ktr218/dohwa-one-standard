# 내용 파일(JSON)

`scripts/make_deck.py --spec` 가 읽는 파일이다. 예시는 `assets/example_spec.json`.

## 전체 모양

```json
{
  "style": "form",
  "title": "과업명",
  "kind": "착수보고",
  "date": "2026. 12. 03.",
  "client": "발주처",
  "org": "수행사",
  "chapters": [
    {"title": "과업의 개요", "slides": [ { 장표 }, { 장표 } ]}
  ]
}
```

- `style` 은 `form`(양식형) 또는 `design`(디자인형). 명령의 `--style` 이 있으면 그것이 이긴다.
- 표지 · 목차 · (디자인형의) 간지는 스크립트가 만든다. `chapters` 에는 본문만 적는다.
- 장 번호와 목차의 쪽 번호는 스크립트가 센다.

## 장표

```json
{
  "title": "관종 선정",
  "lead": "도로 여건과 유지관리를 고려해 구경별 관종을 비교함",
  "take": "2안 PE 다층관 선정 : 시공성과 사업비에서 유리",
  "source": "○○시 수도정비계획(2025)",
  "ratio": [1, 1],
  "cols": [ [ 블록, 블록 ], [ 블록 ] ]
}
```

| 키 | 뜻 | 한도 |
|---|---|---|
| `title` | 제목 | 28자 |
| `lead` | 요지 한 줄. 없으면 그 줄을 비움 | 70자 |
| `take` | 결론 띠. 결정이 있는 장에만 | 70자 |
| `source` | 출처. 「자료 : 」 는 스크립트가 붙임 | |
| `cols` | 단(세로 칸)의 목록. 단마다 블록을 위에서 아래로 쌓음 | 1~3단 |
| `ratio` | 단의 너비 비 | |

글 안에서 `{{ }}` 로 감싼 곳은 강조색 · 굵게 나온다.

## 블록

| `type` | 내용 | 키 |
|---|---|---|
| `head` | 소제목 | `text` |
| `bullets` | 글 | `items` : 문자열 또는 `["글", 단계]`. 단계 0~3 |
| `kv` | 라벨 · 값 | `rows` : `[["라벨", "값"], …]`, `label_w`(라벨 너비 비, 기본 0.26) |
| `table` | 표 | `head`, `rows`, `widths`(칸 너비 비), `align`(칸마다 `l` · `c` · `r`), `hi_col`(강조할 칸 번호, 0부터), `first_col`(첫 칸 강조, 기본 켬), `size`(글씨 크기) |
| `schedule` | 공정표 | `cols`(기간 이름), `rows` : `["작업", 시작, 끝]` 또는 `["작업", 시작, 끝, 1]`(강조색), `label`, `label_w` |
| `figure` | 그림 | `image`(파일 경로. 없으면 그림 자리), `slot`(자리 이름), `caption` |
| `numbers` | 큰 숫자 | `items` : `{"label", "value", "unit", "note"}` 4개까지 |
| `flow` | 절차 흐름 | `steps` : `["단계", "하는 일"]` 6개까지 |
| `note` | 주석 한 줄 | `text` |

- 블록에 `"h": 2` 처럼 적으면 같은 단의 다른 블록보다 그 비만큼 높게 잡는다. `head` 와 `note` 는 높이가 정해져 있다.
- `schedule` 의 시작 · 끝은 `cols` 의 차례(1부터)다.
- `figure` 의 `image` 는 비율을 지켜 자리에 맞춘다. 자리 크기(cm)는 그림 자리에 적혀 나온다.

## 스크립트가 알려 주는 것

만든 뒤 「확인 :」 으로 시작하는 줄이 나오면 고친다.

- 제목 · 요지 · 결론이 한도를 넘음
- 표가 한도(양식형 10줄 · 8칸, 디자인형 6줄 · 5칸)를 넘음
- 큰 숫자 4개, 흐름 6단계를 넘음(넘는 것은 그려지지 않음)
- 한 장 글이 기준(양식형 600자 · 디자인형 260자)을 크게 넘음

스크립트는 글이 칸을 넘치는지 재지 못한다. 긴 문장이 든 표 · 흐름은 그림으로 바꿔 눈으로 확인한다.

## 빈 템플릿 · 패턴 모음

```
python scripts/make_deck.py --list
python scripts/make_deck.py --type kickoff --style form --out 착수보고_틀.pptx --title "과업명" --client "발주처" --org "수행사" --date "2026. 12. 03."
python scripts/make_deck.py --catalog 패턴.pptx --style design
```
