# -*- coding: utf-8 -*-
"""장표(PPTX)를 읽기만 하고 정리할 곳을 찾는다. 바깥 패키지 없이 Python 만 있으면 된다.

    python check_deck.py <파일.pptx>           요약과 지적
    python check_deck.py <파일.pptx> --json    기계가 읽는 결과

장 본문 외에 슬라이드 마스터 · 배치(레이아웃)의 고정 글 · 작은 글씨도 읽고, [확인 필요] 가 남은 곳을 장마다 센다.
파일을 고치지 않는다. 지적은 「정리 대상」 이지 오류가 아니다. 발주처가 준 서식은 그 서식이 먼저다.
"""
import collections
import json
import re
import sys
import zipfile

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
SIZES = {(9906000, 6858000): "A4 가로(27.5×19.05cm)", (10691813, 7559675): "A4 실제 크기(29.7×21.0cm)",
         (12192000, 6858000): "16:9", (9144000, 6858000): "4:3", (9144000, 5143500): "16:9(옛 크기)"}


TODO = "[확인 필요]"
# 끝 장에 인사말만 있는지 볼 때 쓰는 말(띄어쓰기 · 문장부호는 빼고 견줌)
GREET = re.compile(r"(감사합니다|고맙습니다|경청해주셔서감사합니다|들어주셔서감사합니다|감사드립니다|thankyou|thanks|q&a|qna|질의응답|질의및응답|끝)+")


def num(name):
    m = re.search(r"(\d+)\.xml$", name)
    return int(m.group(1)) if m else 0


def para_texts(root):
    """문단마다 글(필드 = 쪽 번호 · 날짜는 뺌)."""
    out = []
    for para in root.iter(A + "p"):
        t = "".join(r.findtext(A + "t") or "" for r in para.findall(A + "r"))
        if t.strip():
            out.append(t.strip())
    return out


def scan_masters(z, ET):
    """슬라이드 마스터 · 배치(레이아웃)를 읽는다. 자리표시자 안내문은 빼고 고정 글만 모은다."""
    masters = sorted((n for n in z.namelist() if re.match(r"ppt/slideMasters/slideMaster\d+\.xml$", n)), key=num)
    layouts = sorted((n for n in z.namelist() if re.match(r"ppt/slideLayouts/slideLayout\d+\.xml$", n)), key=num)
    fixed, tiny = [], collections.Counter()
    for n in masters + layouts:
        root = ET.fromstring(z.read(n))
        where = ("마스터 %d" if "Master" in n else "배치 %d") % num(n)
        for sp in root.iter(P + "sp"):
            if sp.find(P + "nvSpPr/" + P + "nvPr/" + P + "ph") is not None:
                continue  # 자리표시자 : 안내문은 장에 나오지 않는다
            for t in para_texts(sp):
                fixed.append((where, t))
            for el in sp.iter():
                if el.tag in (A + "rPr", A + "defRPr", A + "endParaRPr") and el.get("sz"):
                    if int(el.get("sz")) < 900:
                        tiny[int(el.get("sz")) / 100] += 1
    return {"masters": len(masters), "layouts": len(layouts), "fixed": fixed, "tiny": sorted(tiny.items())}


def scan(path):
    try:
        from xml.etree import ElementTree as ET
        z = zipfile.ZipFile(path)
        pres = ET.fromstring(z.read("ppt/presentation.xml"))
    except Exception as e:  # 암호 · 손상 · ppt(옛 형식)
        return {"error": "열 수 없음 : %s (ppt 는 pptx 로 저장한 뒤 다시)" % type(e).__name__}
    sz = pres.find(P + "sldSz")
    w, h = int(sz.get("cx")), int(sz.get("cy"))
    names = sorted((n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)), key=num)
    fonts, sizes, fills = collections.Counter(), collections.Counter(), collections.Counter()
    slides, spaced, effects, tiny = [], [], [], []
    todo, first_texts, last_texts = collections.OrderedDict(), [], []
    for i, n in enumerate(names, 1):
        root = ET.fromstring(z.read(n))
        chars, texts = 0, []
        runs = para_texts(root)
        if i == 1:
            first_texts = runs
        if i == len(names):
            last_texts = runs
        k = sum(t.count(TODO) for t in runs)
        if k:
            todo[i] = k
        for para in root.iter(A + "p"):
            t = "".join(x.text or "" for x in para.iter(A + "t"))
            if t.strip():
                texts.append(t.strip())
                chars += len(t.strip())
            for r in para.iter(A + "r"):
                rp = r.find(A + "rPr")
                n_ = len((r.findtext(A + "t") or ""))
                if rp is None or not n_:
                    continue
                if rp.get("sz"):
                    sizes[int(rp.get("sz")) / 100] += n_
                for tag in ("latin", "ea"):
                    f = rp.find(A + tag)
                    if f is not None and f.get("typeface") and not f.get("typeface").startswith("+"):
                        fonts[f.get("typeface")] += n_
                        break
        for sp in root.iter(P + "spPr"):
            f = sp.find(A + "solidFill/" + A + "srgbClr")
            if f is not None:
                fills[f.get("val").upper()] += 1
        raw = z.read(n)
        fx = [k for k, pat in (("3D", b"<a:sp3d"), ("3D 회전", b"<a:scene3d"), ("그림자", b"<a:outerShdw"), ("반사", b"<a:reflection"),
                               ("네온", b"<a:glow"), ("그라데이션", b"<a:gradFill")) if pat in raw]
        if fx:
            effects.append((i, fx))
        for t in texts[:6]:
            if re.fullmatch(r"(?:[가-힣A-Za-z]\s+){3,}[가-힣A-Za-z]", t):
                spaced.append((i, t))
        has_title = b'type="title"' in raw or b'type="ctrTitle"' in raw
        slides.append({"i": i, "chars": chars, "title": has_title, "pics": raw.count(b"<p:pic>"), "tables": raw.count(b"<a:tbl>")})
    for sz_, c in sizes.items():
        if sz_ < 9:
            tiny.append((sz_, c))
    m = scan_masters(z, ET)
    # 표지 글(과업명 · 발주처 · 수행사)과 같은 고정 글은 자기 사업 것이므로 넘어간다
    cover = set(first_texts)
    m["fixed"] = [(wh, t) for wh, t in m["fixed"] if t not in cover]
    hit = [bool(GREET.fullmatch(re.sub(r"[\s.!?,~·:\-]", "", t).lower())) for t in last_texts]
    greet = len(names) > 1 and any(hit) and all(h_ or t.isdigit() for h_, t in zip(hit, last_texts))
    return {"w": w, "h": h, "size": SIZES.get((w, h), "%.1f×%.1fcm" % (w / 360000, h / 360000)), "n": len(names),
            "fonts": fonts.most_common(), "sizes": sorted(sizes.items(), key=lambda x: -x[1]), "fills": fills.most_common(),
            "slides": slides, "spaced": spaced, "effects": effects, "tiny": tiny, "masters": m, "greet": greet,
            "todo": todo}


def findings(r):
    out = []
    limit = 600  # 한 장 글 기준(인쇄 배포판). 쪽 크기로 스타일을 가르지 않는다
    main = [f for f, c in r["fonts"] if c >= 0.03 * max(sum(c for _, c in r["fonts"]), 1)]
    if len(main) > 2:
        out.append(("글꼴", "글꼴 %d가지(%s) → 한 가지(굵기만 다르게)로 줄인다. 다른 PC 에 없는 글꼴은 깨진다" % (len(main), " · ".join(main[:5]))))
    if r["tiny"]:
        out.append(("글씨 크기", "9pt 미만 글씨가 있다(%s) → 인쇄해도 읽히지 않는다" % " · ".join("%gpt" % s for s, _ in sorted(r["tiny"])[:4])))
    big = [s for s in r["sizes"] if s[1] >= 0.05 * max(sum(c for _, c in r["sizes"]), 1)]
    if len(big) > 7:
        out.append(("글씨 크기", "자주 쓴 글씨 크기가 %d가지 → 제목 · 요지 · 소제목 · 본문 · 표 · 주석 여섯 가지 안팎으로 맞춘다" % len(big)))
    strong = [c for c, n in r["fills"] if n >= 3 and c not in ("FFFFFF", "000000")]
    if len(strong) > 6:
        out.append(("색", "채움 색 %d가지 → 주색 · 보조색 · 옅은 바탕 · 강조색 네 가지로 줄인다" % len(strong)))
    dense = [s["i"] for s in r["slides"] if s["chars"] > limit * 1.25]
    if dense:
        out.append(("분량", "글이 많은 장 %d곳(%s장, 기준 %d자) → 장을 나누거나 표 · 그림으로 바꾼다"
                    % (len(dense), ",".join(map(str, dense[:12])), limit)))
    notitle = [s["i"] for s in r["slides"][1:] if not s["title"] and s["chars"] > 30]
    if len(notitle) > max(2, r["n"] // 4):
        out.append(("제목", "제목 자리를 쓰지 않은 장 %d곳 → 글상자로 쓴 제목은 개요 · 화면 읽기에 잡히지 않는다" % len(notitle)))
    if r["spaced"]:
        out.append(("띄어 쓴 제목", "글자 사이를 띄어 쓴 제목 %d곳(예 : 「%s」) → 띄어 쓰지 말고 글자 간격을 넓힌다. 검색이 안 된다"
                    % (len(r["spaced"]), r["spaced"][0][1][:20])))
    fx3 = [i for i, f in r["effects"] if "3D" in f or "3D 회전" in f]
    if fx3:
        out.append(("효과", "3D 효과 %d장(%s장) → PDF 로 내보내면 검은 상자가 될 수 있다. 없앤다" % (len(fx3), ",".join(map(str, fx3[:10])))))
    soft = [i for i, f in r["effects"] if set(f) & {"그림자", "반사", "네온"}]
    if len(soft) > r["n"] // 3:
        out.append(("효과", "그림자 · 반사 · 네온 효과가 %d장에 있다 → 없애고 선 · 여백으로 구분한다" % len(soft)))
    grad = [i for i, f in r["effects"] if "그라데이션" in f]
    if len(grad) * 3 > r["n"]:
        out.append(("효과", "그라데이션이 %d장에 있다 → 인쇄하면 탁해진다. 한 가지 색으로 채운다" % len(grad)))
    m = r["masters"]
    if m["masters"] > 1:
        out.append(("마스터", "슬라이드 마스터 %d벌 → 여러 파일을 합친 흔적. 한 벌로 맞춘다" % m["masters"]))
    if m["fixed"]:
        ex = " · ".join("%s 「%s」" % (wh, t[:24]) for wh, t in m["fixed"][:3])
        out.append(("마스터에 남은 글", "마스터 · 배치에 고정 글 %d곳(%s) → 다른 사업의 이름 · 일자가 아닌지 열어서 확인한다"
                    % (len(m["fixed"]), ex)))
    if m["tiny"]:
        out.append(("글씨 크기", "마스터 · 배치에 9pt 미만 글씨가 있다(%s) → 모든 장에 작게 찍힌다"
                    % " · ".join("%gpt" % s for s, _ in m["tiny"][:4])))
    if r["greet"]:
        out.append(("끝 장", "끝 장(%d장)이 인사말뿐이다 → 빼고 향후 일정 · 요청사항으로 끝낸다" % r["n"]))
    if r["size"] != "A4 가로(27.5×19.05cm)":
        out.append(("크기", "쪽 크기 %s → 장표는 인쇄해서 나눠 보므로 A4 가로(27.5×19.05cm)로 맞춘다. "
                            "16:9 · 4:3 을 A4 에 찍으면 여백이 남고 글씨가 작아진다" % r["size"]))
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 1
    r = scan(args[0])
    if "error" in r:
        print(r["error"])
        return 1
    f = findings(r)
    todo = r["todo"]
    if "--json" in sys.argv:
        print(json.dumps({"size": r["size"], "slides": r["n"], "fonts": r["fonts"][:8], "sizes": r["sizes"][:8],
                          "masters": r["masters"]["masters"], "layouts": r["masters"]["layouts"],
                          "master_text": [{"where": a, "text": b} for a, b in r["masters"]["fixed"][:20]],
                          "todo": {"total": sum(todo.values()), "slides": {str(k): v for k, v in todo.items()}},
                          "findings": [{"item": a, "text": b} for a, b in f]}, ensure_ascii=False, indent=1))
        return 0
    chars = sorted(s["chars"] for s in r["slides"]) or [0]
    print("쪽 크기   %s · %d장" % (r["size"], r["n"]))
    print("글꼴      %s" % (" · ".join("%s" % f_ for f_, _ in r["fonts"][:5]) or "(테마 글꼴)"))
    print("글씨 크기 %s" % " · ".join("%gpt" % s for s, _ in r["sizes"][:6]))
    print("한 장 글  중앙 %d자 · 가장 많은 장 %d자" % (chars[len(chars) // 2], chars[-1]))
    print("그림 %d개 · 표 %d개" % (sum(s["pics"] for s in r["slides"]), sum(s["tables"] for s in r["slides"])))
    print("마스터    %d벌 · 배치 %d개" % (r["masters"]["masters"], r["masters"]["layouts"]))
    if todo:
        print("%s %d곳 (%s)" % (TODO, sum(todo.values()), " · ".join("%d장 %d" % (k, v) for k, v in todo.items())))
    else:
        print("%s 없음" % TODO)
    print("정리할 곳 %d가지" % len(f))
    for a, b in f:
        print("  [%s] %s" % (a, b))
    return 0


if __name__ == "__main__":
    sys.exit(main())
