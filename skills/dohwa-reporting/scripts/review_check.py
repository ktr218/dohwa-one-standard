# -*- coding: utf-8 -*-
"""상하수도 설계 검토의견 유형 점검표를 낸다. Python 표준 라이브러리만 쓴다.

    python review_check.py --list
    python review_check.py --stage 기술심의 --disc water_pipe --fac urban
    python review_check.py --disc sewer_pipe --fac river deep --top 20
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "assets" / "review_types.json"
FREQ_ORDER = {"자주": 0, "보통": 1, "가끔": 2}


def load_data(path=DATA):
    text = Path(path).read_bytes().decode("utf-8-sig")
    return json.loads(text)


def positive_int(value):
    try:
        n = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("정수여야 함 : %s" % value)
    if n < 1:
        raise argparse.ArgumentTypeError("1 이상이어야 함 : %s" % value)
    return n


def flatten_codes(groups):
    out = []
    for g in groups or []:
        for tok in g:
            for part in tok.split(","):
                part = part.strip()
                if part and part not in out:
                    out.append(part)
    return out


def format_list(data):
    lines = ["□ 단계 (--stage)"]
    lines.append("○ " + " · ".join(data["stages"]))
    lines.append("")
    lines.append("□ 분야 (--disc)")
    for k, v in data["disc"].items():
        lines.append("○ %s : %s" % (k, v))
    lines.append("")
    lines.append("□ 시설 (--fac)")
    for k, v in data["fac"].items():
        lines.append("○ %s : %s" % (k, v))
    return "\n".join(lines)


def filter_and_sort(data, stage=None, discs=None, facs=None):
    disc_set = set(discs or [])
    fac_set = set(facs or [])
    matched = []
    for item in data["types"]:
        if stage and stage not in item["stages"]:
            continue
        if disc_set and item["disc"] and not (set(item["disc"]) & disc_set):
            continue
        if fac_set and item["fac"] and not (set(item["fac"]) & fac_set):
            continue
        matched.append(item)

    def sort_key(item):
        freq_rank = FREQ_ORDER.get(item["freq"], 9)
        fac_hit = 0 if (fac_set and (set(item["fac"]) & fac_set)) else 1
        return (freq_rank, fac_hit, item["code"])

    matched.sort(key=sort_key)
    return matched


def format_checklist(data, stage=None, discs=None, facs=None, top=15):
    stage_label = stage if stage else "전체"
    disc_label = ", ".join(data["disc"][d] for d in discs) if discs else "전체"
    fac_label = ", ".join(data["fac"][f] for f in facs) if facs else "전체"

    items = filter_and_sort(data, stage=stage, discs=discs, facs=facs)
    if top is not None and top > 0:
        items = items[:top]

    fields = data["fields"]
    acts = data["acts"]
    lines = ["□ 조건 : %s · %s · %s" % (stage_label, disc_label, fac_label)]
    if not items:
        if stage:
            lines.append("○ 조건에 맞는 유형이 없음 (단계 조건을 빼고 다시 보라)")
        else:
            lines.append("○ 조건에 맞는 유형이 없음 (분야 · 시설 조건을 줄여 보라)")
    else:
        for item in items:
            lines.append("")
            lines.append("□ [%s] %s (%s)" % (fields[item["field"]], item["item"], item["freq"]))
            lines.append("○ 묻는 말 : %s" % item["ask"])
            lines.append("○ 조치 방향 : %s (%s)" % (item["act"], acts[item["act_type"]]))
            lines.append("○ 근거 : %s" % item["basis"])
    lines.append("")
    lines.append("※ 자주 · 보통 · 가끔은 나오는 정도를 셋으로 나눈 것임")
    return "\n".join(lines)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="상하수도 설계 검토의견 점검표 생성")
    ap.add_argument("--data", default=str(DATA), help="검토의견 유형표 JSON 경로")
    ap.add_argument("--stage", help="심의 · 검토 단계 (--list 참고)")
    ap.add_argument("--disc", nargs="+", action="append", help="공종 · 분야 코드 (여럿 가능)")
    ap.add_argument("--fac", nargs="+", action="append", help="시설 · 여건 코드 (여럿 가능)")
    ap.add_argument("--top", type=positive_int, default=15, help="상위 N개만 출력 (1 이상, 기본 15)")
    ap.add_argument("--list", action="store_true", help="단계 · 분야 · 시설 코드 목록만 출력")
    args = ap.parse_args(argv)
    data = load_data(args.data)

    if args.list:
        print(format_list(data))
        return 0

    if args.stage and args.stage not in data["stages"]:
        sys.stderr.write("알 수 없는 단계 : %s (--list 로 확인)\n" % args.stage)
        return 2

    discs = flatten_codes(args.disc)
    bad_disc = [d for d in discs if d not in data["disc"]]
    if bad_disc:
        sys.stderr.write("알 수 없는 분야 : %s (--list 로 확인)\n" % ", ".join(bad_disc))
        return 2

    facs = flatten_codes(args.fac)
    bad_fac = [f for f in facs if f not in data["fac"]]
    if bad_fac:
        sys.stderr.write("알 수 없는 시설 : %s (--list 로 확인)\n" % ", ".join(bad_fac))
        return 2

    print(format_checklist(data, stage=args.stage, discs=discs, facs=facs, top=args.top))
    return 0


if __name__ == "__main__":
    sys.exit(main())
