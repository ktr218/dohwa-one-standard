"""보고자료 한글(HWPX) 틀(dohwa-reporting) 점검. 바깥 패키지 없이 돈다."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "dohwa-reporting"
FORMS = SKILL / "assets" / "forms"
SPEC = json.loads((SKILL / "assets" / "forms.json").read_text(encoding="utf-8"))

# 틀마다 반드시 있어야 하는 머리(회사 보고자료 양식의 큰 제목 · 표 칸)
HEADS = {
    "brief": ["(검토배경)", "현  황", "문제점 및 검토내용", "향후 추진계획"],
    "brief_b": ["(검토배경)", "□ (현황)", "□ (문제점)", "□ (검토의견)", "□ (향후계획)", "⇒ [결론 · 건의]"],
    "brief_c": ["보 고 서", "(검토배경)", "현  황", "문제점 및 검토내용", "향후 추진계획"],
    "summary": ["사 업 개 요", "사업개요", "위치도 및 시설현황", "사업내용", "사업비", "사업효과 및 향후계획"],
    "summary_b": ["사 업 개 요", "1", "2", "3", "사업개요", "위치도 및 시설현황", "사업내용", "사업비", "사업효과 및 향후계획"],
    "summary_c": ["사 업 개 요", "사업개요", "위치도 및 시설현황", "사업내용", "사업비", "사업효과 및 향후계획"],
    "progress": ["공 정 보 고", "과업개요", "공정현황", "전월누계", "금월실적", "세부공정표", "금월 추진 및 익월 예정",
                 "공정부진 사유 및 만회대책", "감독관 지시 · 협의사항 처리결과"],
    "progress_b": ["[보고 월] 공정보고", "공정현황", "전월누계", "금월실적", "금월 추진([월])", "익월 예정([월])",
                   "공정부진 사유", "만회대책"],
    "progress_c": ["공 정 보 고", "과업개요", "공정현황", "전월누계", "금월", "누계", "계획", "실적", "대비",
                   "세부공정표", "금월 추진 및 익월 예정", "공정부진 사유 및 만회대책"],
    "review": ["검토 배경 및 목적", "검토 조건", "검토 내용", "검토 결과", "결론 및 건의"],
    "review_b": ["붙 임 1", "[검토 주제]", "검토 내용", "붙 임 2", "[근거 자료]"],
    "review_c": ["검토의견", "분 야", "검토내용", "비 고", "[의견 1]", "[의견 2]", "[의견 3]"],
    "action": ["검 토 의 견  조 치 결 과 서", "[발주처]", "□ 검토의견 조치결과", "구 분", "검토의견", "조치결과",
               "반영여부", "반영", "미반영", "비 고"],
    "action_b": ["보완사항 조치결과", "구 분", "보완사항(검토의견)", "조치결과(조치계획)", "비 고",
                 "◦ [의견]", "▷ [조치]", "반영 (p.[쪽])", "반영 첨부#1"],
    "action_c": ["심의의견 조치결과서", "□ 심의위원 현황", "소 속", "성 명", "위원장", "[위원]",
                 "□ 심의의견 조치결과", "심의의견", "조치결과", "반영여부", "반영", "일부반영", "원안적용", "비 고"],
    "minutes": ["회     의     록", "□ 과 업 명", "□ 일    시", "□ 장    소", "□ 세부내용", "구 분", "회 의 내 용",
                "참 석 자", "회의 내용"],
    "minutes_b": ["회     의     록", "사 업 명", "회의일자", "장    소", "참 석 자", "회의내용", "결정사항", "향후조치"],
    "minutes_c": ["공동업무 착수 회의록", "□ 용역 개요", "공동수급 지분", "지 분(%)", "업무분장",
                  "[수행사 1]", "[수행사 2]", "○ 주관", "△ 협조", "협의 내용", "회 사", "직 위", "성 명", "서 명"],
    "consult": ["협의 배경 및 목적", "현  황", "협의 요청 사항", "근거 법령", "검토 방안", "붙임"],
    "consult_b": ["협의자료", "현장사진", "[사진]", "[위치 · 내용]"],
    "consult_c": ["인허가 담당기관표", "구 분", "담당기관", "담당부서", "담 당 자", "연 락 처", "비 고",
                  "도로점용", "하천점용", "산지전용", "농지전용", "문화재", "환경영향", "군 협의"],
    "ve4": ["[별지 제4호 서식]", "설계의 경제성검토 조치내용", "사 업 명", "공종별 적용집계",
            "공 종", "제안 건수", "반영 건수", "VE수행 전(원)", "VE수행 후(원)", "증감액(원)",
            "분야별 적용 현황", "제안번호", "제안내용", "조치내용", "반영여부"],
    "ve11": ["[별지 제11호 서식]", "설계VE 제안의 설계반영결과 보고", "사 업 명", "대안별 반영 현황",
             "제안 No.", "제 안 명", "공사비 절감액(VE 종료 후)", "LCC 절감액",
             "공사비 절감액(최종)", "LCC 절감액(최종)", "반영여부",
             "반영여부는 반영, 수정반영, 미반영으로 표시", "수정반영 및 최종 미반영 사유", "제안내용", "사 유"],
    "heads": ["1. 위아래 굵은 선 (line)", "2. 검정 굵은 띠 (blackbar)", "3. 하늘 띠 상자 (skybox)",
              "4. 밑줄 제목 (underline)", "5. 그림자 상자 (shadow)", "6. 색 줄 (tricolor)",
              "7. 짧은 막대 + 이중 선 (navytop)", "8. 라벨 + 상자 (label)",
              "[사업명]", "[보고 제목]"],
}
A_FORMS = ("brief", "summary", "progress", "review", "action", "minutes", "consult")
A_FORM_SHA256 = {
    "brief": "004828550b6f2de2eb759d9697856ad74f483eac086ecac582ffa153d86cb21f",
    "summary": "e27f24b50936066ef7b28a4d588dd72c4e9f818cf4150cddb8a246b8885f43be",
    "progress": "358527ef8ba4e8532dae0401a806c4a7c871e49165c8c9de9786aee4dd89166b",
    "review": "ec5c6cd5279e76acf0d1261d6a1a37a27a7996c789f4666e9b186eb2ec132061",
    "action": "37ad6659cdf90234e5acd6122a2ae790c24fa956e0d2379599fcaa09fe9ce038",
    "minutes": "27999a89ffd535206d401784be156d159ebec9d5481c544a8a87333bc84a4825",
    "consult": "89f1b839d31de4733dbcac86056f8627e9796bac1e4ecce89ae63be8fda3f974",
}
HEAD_KEYS = ("line", "blackbar", "skybox", "underline", "shadow", "tricolor", "navytop", "label")
HEAD_NAMES = ("위아래 굵은 선", "검정 굵은 띠", "하늘 띠 상자", "밑줄 제목",
              "그림자 상자", "색 줄", "짧은 막대 + 이중 선", "라벨 + 상자")
COMPANY_FONTS = {"HY헤드라인M", "휴먼명조", "한양중고딕", "맑은 고딕"}
LANDSCAPE = {"action", "action_c", "review_c", "consult_c", "ve4", "ve11"}
BLUE_HEAD = {"brief_b", "summary_b", "review_b"}
CLOSED_ONLY = {"action", "action_b", "action_c", "minutes", "minutes_b", "consult_b", "heads"}
NAVY_BAR = {"brief", "brief_c", "summary", "summary_c", "progress", "progress_c", "review", "review_b", "consult"}

NS = {
    "hc": "http://www.hancom.co.kr/hwpml/2011/core",
    "hh": "http://www.hancom.co.kr/hwpml/2011/head",
    "hp": "http://www.hancom.co.kr/hwpml/2011/paragraph",
    "hs": "http://www.hancom.co.kr/hwpml/2011/section",
}

NOT_ALLOWED = {
    "개인 폴더 경로": r"[A-Za-z]:[\\/]+Users[\\/]",
    "메일 주소": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    "전화번호 꼴": r"\b0\d{1,2}-\d{3,4}-\d{4}\b",
    "회사 표기": r"㈜|주식회사",
    "마크다운 굵게 · 제목": r"\*\*|###",
    "이모지": "[\U0001F300-\U0001FAFF☀-⛿✀-➿]",
}


def body_text(path):
    """section0.xml 의 글(hp:t)만 이어 붙인다."""
    with zipfile.ZipFile(path) as z:
        xml = z.read("Contents/section0.xml").decode("utf-8")
    return " ".join(re.findall(r"<hp:t>([^<]*)</hp:t>", xml))


def all_text(path):
    with zipfile.ZipFile(path) as z:
        return " ".join(z.read(n).decode("utf-8", "replace") for n in z.namelist())


def assert_valid_hwpx_structure(case, path, allowed_fonts=COMPANY_FONTS):
    """HWPX 패키지 · XML 참조 · header itemCnt · 표 병합 격자 · 행별 너비 합 검증."""
    with zipfile.ZipFile(path) as z:
        case.assertIsNone(z.testzip())
        first = z.infolist()[0]
        case.assertEqual(first.filename, "mimetype", "mimetype 이 맨 앞이 아님")
        case.assertEqual(first.compress_type, zipfile.ZIP_STORED, "mimetype 은 압축하지 않음")
        case.assertEqual(z.read("mimetype"), b"application/hwp+zip")
        for n in ("Contents/header.xml", "Contents/section0.xml", "Contents/content.hpf",
                  "META-INF/container.xml", "version.xml"):
            case.assertIn(n, z.namelist())
        hdr_xml = z.read("Contents/header.xml").decode("utf-8")
        sec_xml = z.read("Contents/section0.xml").decode("utf-8")

    hdr = ET.fromstring(hdr_xml)
    sec = ET.fromstring(sec_xml)

    # 글꼴 체크
    fonts = {el.attrib["face"] for el in hdr.findall(".//hh:font", NS)}
    case.assertTrue(fonts <= allowed_fonts, f"허용 글꼴 밖 : {fonts - allowed_fonts}")

    # header 목록 itemCnt == 실제 항목 수
    list_checks = [
        (".//hh:fontfaces", "hh:fontface", "itemCnt"),
        (".//hh:borderFills", "hh:borderFill", "itemCnt"),
        (".//hh:charProperties", "hh:charPr", "itemCnt"),
        (".//hh:tabProperties", "hh:tabPr", "itemCnt"),
        (".//hh:paraProperties", "hh:paraPr", "itemCnt"),
        (".//hh:styles", "hh:style", "itemCnt"),
    ]
    for parent_xpath, child_tag, attr in list_checks:
        parent = hdr.find(parent_xpath, NS)
        case.assertIsNotNone(parent, f"{parent_xpath} 없음")
        children = parent.findall(child_tag, NS)
        case.assertEqual(int(parent.attrib[attr]), len(children),
                         f"{parent_xpath} {attr}={parent.attrib[attr]} != 실제 {len(children)}")
    for ff in hdr.findall(".//hh:fontface", NS):
        case.assertEqual(int(ff.attrib["fontCnt"]), len(ff.findall("hh:font", NS)))

    # 정의된 id 집합
    char_ids = {el.attrib["id"] for el in hdr.findall(".//hh:charProperties/hh:charPr", NS)}
    para_ids = {el.attrib["id"] for el in hdr.findall(".//hh:paraProperties/hh:paraPr", NS)}
    bf_ids = {el.attrib["id"] for el in hdr.findall(".//hh:borderFills/hh:borderFill", NS)}
    style_ids = {el.attrib["id"] for el in hdr.findall(".//hh:styles/hh:style", NS)}
    font_ids_by_lang = {
        ff.attrib["lang"].lower(): {f.attrib["id"] for f in ff.findall("hh:font", NS)}
        for ff in hdr.findall(".//hh:fontface", NS)
    }

    # charPr 의 fontRef(언어 7종)가 각 fontface 목록 id 에 정의됨
    for cp in hdr.findall(".//hh:charProperties/hh:charPr", NS):
        fref = cp.find("hh:fontRef", NS)
        case.assertIsNotNone(fref, f"charPr id={cp.attrib.get('id')} 에 fontRef 없음")
        for lang in ("hangul", "latin", "hanja", "japanese", "other", "symbol", "user"):
            case.assertIn(lang, fref.attrib, f"fontRef 에 {lang} 없음")
            case.assertIn(lang, font_ids_by_lang, f"fontface 에 {lang} 없음")
            case.assertIn(fref.attrib[lang], font_ids_by_lang[lang],
                          f"미정의 fontRef {lang}={fref.attrib[lang]}")

    # section0.xml 의 모든 charPrIDRef · paraPrIDRef · borderFillIDRef · styleIDRef 가 header 에 정의됨
    for el in sec.iter():
        if "charPrIDRef" in el.attrib:
            case.assertIn(el.attrib["charPrIDRef"], char_ids,
                          f"미정의 charPrIDRef={el.attrib['charPrIDRef']}")
        if "paraPrIDRef" in el.attrib:
            case.assertIn(el.attrib["paraPrIDRef"], para_ids,
                          f"미정의 paraPrIDRef={el.attrib['paraPrIDRef']}")
        if "borderFillIDRef" in el.attrib:
            case.assertIn(el.attrib["borderFillIDRef"], bf_ids,
                          f"미정의 borderFillIDRef={el.attrib['borderFillIDRef']}")
        if "styleIDRef" in el.attrib:
            case.assertIn(el.attrib["styleIDRef"], style_ids,
                          f"미정의 styleIDRef={el.attrib['styleIDRef']}")

    # 쪽 본문 폭 · 높이 계산
    ppr = sec.find(".//hp:pagePr", NS)
    case.assertIsNotNone(ppr, "hp:pagePr 없음")
    margin = ppr.find("hp:margin", NS)
    case.assertIsNotNone(margin, "hp:margin 없음")
    pw, ph = int(ppr.attrib["width"]), int(ppr.attrib["height"])
    eff_w, eff_h = (ph, pw) if ppr.attrib.get("landscape") == "NARROWLY" else (pw, ph)
    body_w = eff_w - int(margin.attrib["left"]) - int(margin.attrib["right"])
    body_h = (eff_h - int(margin.attrib["top"]) - int(margin.attrib["bottom"])
              - int(margin.attrib["header"]) - int(margin.attrib["footer"]))

    # 표마다 병합 격자 · 행별 너비 합 · 쪽 본문 폭 이내 검사
    for tbl in sec.findall(".//hp:tbl", NS):
        row_cnt = int(tbl.attrib["rowCnt"])
        col_cnt = int(tbl.attrib["colCnt"])
        tbl_sz = tbl.find("hp:sz", NS)
        tbl_w = int(tbl_sz.attrib["width"])
        tbl_h = int(tbl_sz.attrib["height"])
        case.assertGreater(row_cnt, 0)
        case.assertGreater(col_cnt, 0)
        # 다열 mm 반올림 오차(열마다 최대 0.5 HWPUNIT + A4 높이 반올림) 고려, 기본 2 HWPUNIT
        w_tol = max(2, col_cnt // 2 + 1)
        case.assertLessEqual(tbl_w, body_w + w_tol,
                             f"표 너비 {tbl_w} > 쪽 본문 폭 {body_w} (허용 {w_tol})")

        grid = [[False] * col_cnt for _ in range(row_cnt)]
        row_widths = [0] * row_cnt
        col_heights = [0] * col_cnt
        for tc in tbl.findall("./hp:tr/hp:tc", NS):
            addr = tc.find("hp:cellAddr", NS)
            span = tc.find("hp:cellSpan", NS)
            sz = tc.find("hp:cellSz", NS)
            c0, r0 = int(addr.attrib["colAddr"]), int(addr.attrib["rowAddr"])
            cs, rs = int(span.attrib["colSpan"]), int(span.attrib["rowSpan"])
            w = int(sz.attrib["width"])
            h = int(sz.attrib["height"])
            case.assertGreaterEqual(c0, 0)
            case.assertGreaterEqual(r0, 0)
            case.assertGreater(cs, 0)
            case.assertGreater(rs, 0)
            case.assertLessEqual(c0 + cs, col_cnt, f"열 범위 초과: {c0}+{cs}>{col_cnt}")
            case.assertLessEqual(r0 + rs, row_cnt, f"행 범위 초과: {r0}+{rs}>{row_cnt}")
            for r in range(r0, r0 + rs):
                row_widths[r] += w
                for c in range(c0, c0 + cs):
                    case.assertFalse(grid[r][c], f"셀 겹침: ({r},{c})")
                    grid[r][c] = True
            for c in range(c0, c0 + cs):
                col_heights[c] += h

        for r in range(row_cnt):
            for c in range(col_cnt):
                case.assertTrue(grid[r][c], f"빈 격자 칸: ({r},{c})")
            case.assertLessEqual(abs(row_widths[r] - tbl_w), 2,
                                 f"행 {r} 너비 합 {row_widths[r]} != 표 너비 {tbl_w}")
        for c in range(col_cnt):
            case.assertLessEqual(abs(col_heights[c] - tbl_h), 2,
                                 f"열 {c} 높이 합 {col_heights[c]} != 표 높이 {tbl_h}")

    # 쪽별 고정 높이 칸(표 높이) + 고정 빈 줄(vgap · gap) 합 <= 본문 높이
    para_prev = {}
    for pp in hdr.findall(".//hh:paraProperties/hh:paraPr", NS):
        prev_el = pp.find(".//hp:case/hh:margin/hc:prev", NS)
        para_prev[pp.attrib["id"]] = int(prev_el.attrib["value"]) if prev_el is not None else 0
    pages = [[]]
    for p in sec.findall("./hp:p", NS):
        if p.attrib.get("pageBreak") == "1" and pages[-1]:
            pages.append([])
        pages[-1].append(p)
    for pg_idx, pg in enumerate(pages, 1):
        fixed_h = 0
        for p in pg:
            tbls = p.findall(".//hp:tbl", NS)
            if tbls:
                fixed_h += sum(int(t.find("hp:sz", NS).attrib["height"]) for t in tbls)
            else:
                txt = "".join(t.text or "" for t in p.findall(".//hp:t", NS))
                if not txt.strip():
                    prev = para_prev.get(p.attrib.get("paraPrIDRef", "0"), 0)
                    if prev > 0:
                        fixed_h += prev + 100
        case.assertLessEqual(fixed_h, body_h + 2,
                             f"{pg_idx}쪽 고정 높이 합 {fixed_h} > 본문 높이 {body_h}")


class Forms(unittest.TestCase):
    def assert_valid_hwpx_structure(self, path):
        assert_valid_hwpx_structure(self, path, allowed_fonts=COMPANY_FONTS)

    def test_all_forms_exist_and_match_spec(self):
        keys = [f["key"] for f in SPEC["forms"]]
        self.assertEqual(len(keys), 24)
        self.assertEqual(sorted(keys), sorted(HEADS))
        self.assertEqual({p.stem for p in FORMS.glob("*.hwpx")}, set(HEADS), "틀 폴더의 파일이 목록과 다름")

    def test_variant_metadata_and_abc_coverage(self):
        by_kind = {}
        for f in SPEC["forms"]:
            with self.subTest(form=f["key"]):
                for field in ("kind", "variant", "variant_name", "when"):
                    self.assertTrue(f.get(field), f"{field} 없음")
                self.assertIn(f["variant"], {"A", "B", "C"})
            by_kind.setdefault(f["kind"], []).append(f)
        self.assertEqual(set(by_kind),
                         {"brief", "summary", "progress", "review", "action", "minutes", "consult", "ve", "heads"})
        for kind, items in by_kind.items():
            with self.subTest(kind=kind):
                if kind == "ve":
                    self.assertEqual({f["key"] for f in items}, {"ve4", "ve11"})
                elif kind == "heads":
                    self.assertEqual({f["key"] for f in items}, {"heads"})
                else:
                    self.assertEqual([f["variant"] for f in items], ["A", "B", "C"])
                    self.assertEqual({f["key"] for f in items}, {kind, f"{kind}_b", f"{kind}_c"})

    def test_each_is_a_hwpx_package_and_valid_xml_structure(self):
        for key in HEADS:
            with self.subTest(form=key):
                self.assert_valid_hwpx_structure(FORMS / f"{key}.hwpx")

    def test_heads_are_in_the_text(self):
        for key, heads in HEADS.items():
            text = body_text(FORMS / f"{key}.hwpx")
            for h in heads:
                with self.subTest(form=key, head=h):
                    self.assertIn(h, text)

    def test_page_and_font(self):
        for key in HEADS:
            with self.subTest(form=key):
                x = all_text(FORMS / f"{key}.hwpx")
                self.assertIn('width="59528" height="84188"', x, "A4 가 아님")
                fonts = set(re.findall(r'face="([^"]+)"', x))
                self.assertTrue(fonts <= COMPANY_FONTS, f"회사 글꼴 밖 : {fonts - COMPANY_FONTS}")
                colors = set(re.findall(r'textColor="(#[0-9A-Fa-f]{6})"', x))
                self.assertTrue(colors <= {"#000000", "#FFFFFF"}, f"글자 색 : {colors}")

    def test_orientation(self):
        """가로 집합(action · action_c · review_c · consult_c · ve4 · ve11)만 가로(NARROWLY), 나머지는 세로(WIDELY)"""
        for key in HEADS:
            with self.subTest(form=key):
                x = all_text(FORMS / f"{key}.hwpx")
                want = "NARROWLY" if key in LANDSCAPE else "WIDELY"
                self.assertEqual(re.findall(r'<hp:pagePr landscape="(\w+)"', x), [want])

    def test_common_frame(self):
        """공통 틀 : 쪽 번호 「- 1 -」, 표 머리 색(회색 D6D6D6 · 파랑 DCE9F5 · F2F2F2), 막대 · 열린 표"""
        for key in HEADS:
            with self.subTest(form=key):
                x = all_text(FORMS / f"{key}.hwpx")
                if key == "minutes":
                    self.assertNotIn("<hp:pageNum", x)
                else:
                    self.assertIn('<hp:pageNum pos="BOTTOM_CENTER" formatType="DIGIT" sideChar="-"/>', x)
                if key in BLUE_HEAD:
                    self.assertIn('faceColor="#DCE9F5"', x, "파랑 표 머리 없음")
                elif key == "action_b":
                    self.assertIn('faceColor="#F2F2F2"', x, "보완사항형 표 머리 F2F2F2 없음")
                elif key not in ("minutes", "heads"):
                    self.assertIn('faceColor="#D6D6D6"', x, "표 머리 회색 없음")
                if key == "summary_b":
                    self.assertIn('faceColor="#315F97"', x, "파랑 띠 번호 칸 없음")
                    self.assertIn('faceColor="#EBF1F8"', x, "파랑 띠 제목 칸 없음")
                if key in NAVY_BAR:
                    self.assertIn('faceColor="#000066"', x, "큰 제목 막대 없음")
                if key not in CLOSED_ONLY:
                    self.assertIn('<hh:leftBorder type="NONE" width="0.12 mm" color="#000000"/>'
                                  '<hh:rightBorder type="SOLID" width="0.12 mm" color="#000000"/>'
                                  '<hh:topBorder type="SOLID" width="0.4 mm" color="#000000"/>', x, "열린 표 아님")

    def test_nothing_private_or_decorative(self):
        for key in HEADS:
            x = all_text(FORMS / f"{key}.hwpx")
            for label, pat in NOT_ALLOWED.items():
                with self.subTest(form=key, check=label):
                    self.assertIsNone(re.search(pat, x), f"{label} 이(가) 보임")

    def test_body_is_placeholders_only(self):
        """채울 곳은 대괄호 자리 글이어야 한다. 대괄호 밖에 숫자가 들어간 줄(실제 값)이 없는지 본다."""
        allowed = re.compile(r"^(\d(안|\.|부\.)?|첨부#\d)$")  # 번호 · 1안 · 붙임 1. · 1부. · 첨부#1
        for key in HEADS:
            outside = re.sub(r"\[[^\]]*\]", " ", body_text(FORMS / f"{key}.hwpx"))
            for tok in re.findall(r"\S*\d\S*", outside):
                with self.subTest(form=key, token=tok):
                    self.assertRegex(tok, allowed, "대괄호 밖에 값이 있음")

    def test_committed_forms_are_what_the_script_makes_and_deterministic(self):
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            for d in (d1, d2):
                r = subprocess.run([sys.executable, "-X", "utf8", str(SKILL / "scripts" / "make_forms.py"), "--out", d],
                                   capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            for key in HEADS:
                new1, new2, old = Path(d1) / f"{key}.hwpx", Path(d2) / f"{key}.hwpx", FORMS / f"{key}.hwpx"
                with self.subTest(form=key):
                    self.assertEqual(new1.read_bytes(), new2.read_bytes(), "두 번 만들었을 때 바이트가 다름")
                    with zipfile.ZipFile(new1) as a, zipfile.ZipFile(old) as b:
                        self.assertEqual(a.namelist(), b.namelist())
                        for n in a.namelist():
                            self.assertEqual(a.read(n), b.read(n), f"{n} → make_forms.py 로 다시 만들 것")
                    self.assertEqual(new1.read_bytes(), old.read_bytes(), "zip 바이트가 다름")

    def test_docs_point_to_every_form(self):
        doc = (SKILL / "references" / "report-forms.md").read_text(encoding="utf-8")
        for key in HEADS:
            self.assertIn(f"assets/forms/{key}.hwpx", doc, key)

    def test_list_heads_cli_has_8_lines(self):
        r = subprocess.run([sys.executable, "-X", "utf8", str(SKILL / "scripts" / "make_forms.py"), "--list-heads"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
        self.assertEqual(len(lines), 8)
        for i, (k, name) in enumerate(zip(HEAD_KEYS, HEAD_NAMES), 1):
            self.assertIn(str(i), lines[i - 1])
            self.assertIn(k, lines[i - 1])
            self.assertIn(name, lines[i - 1])

    def test_each_head_style_on_brief_is_valid_and_deterministic(self):
        script = str(SKILL / "scripts" / "make_forms.py")
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            for head in HEAD_KEYS:
                with self.subTest(head=head):
                    for d in (d1, d2):
                        r = subprocess.run([sys.executable, "-X", "utf8", script,
                                            "--form", "brief", "--head", head, "--out", d],
                                           capture_output=True, text=True, encoding="utf-8")
                        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                    p1 = Path(d1) / f"brief_{head}.hwpx"
                    p2 = Path(d2) / f"brief_{head}.hwpx"
                    self.assertTrue(p1.exists())
                    self.assertEqual(p1.read_bytes(), p2.read_bytes(), "같은 인자 두 번 바이트가 다름")
                    self.assert_valid_hwpx_structure(p1)

    def test_head_on_cover_and_warning_when_no_title_or_cover(self):
        script = str(SKILL / "scripts" / "make_forms.py")
        with tempfile.TemporaryDirectory() as d:
            # 표지형(title_box 없음)은 표지에 적용하고 본문 첫머리에 넣지 않음
            r_cov = subprocess.run([sys.executable, "-X", "utf8", script,
                                    "--form", "brief_c", "--head", "skybox", "--out", d],
                                   capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r_cov.returncode, 0, r_cov.stderr)
            cov_path = Path(d) / "brief_c_skybox.hwpx"
            self.assert_valid_hwpx_structure(cov_path)
            self.assertIn('faceColor="#E8F1FA"', all_text(cov_path))
            # title_box · cover 모두 없으면 경고 한 줄
            r_none = subprocess.run([sys.executable, "-X", "utf8", script,
                                     "--form", "minutes", "--head", "skybox", "--out", d],
                                    capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r_none.returncode, 0, r_none.stderr)
            self.assertIn("경고", r_none.stderr)
            self.assert_valid_hwpx_structure(Path(d) / "minutes_skybox.hwpx")

    def test_heads_sample_contains_all_8_names(self):
        text = body_text(FORMS / "heads.hwpx")
        for k, name in zip(HEAD_KEYS, HEAD_NAMES):
            with self.subTest(head=k):
                self.assertIn(name, text)
                self.assertIn(f"({k})", text)

    def test_heads_shadow_box_center_align_and_spacing(self):
        with zipfile.ZipFile(FORMS / "heads.hwpx") as z:
            hdr_xml = z.read("Contents/header.xml").decode("utf-8")
            sec_xml = z.read("Contents/section0.xml").decode("utf-8")
        # 2번 blackbar · 5번 shadow 에 배분 정렬(DISTRIBUTE) 없음
        self.assertNotIn('horizontal="DISTRIBUTE"', hdr_xml)
        hdr = ET.fromstring(hdr_xml)
        sec = ET.fromstring(sec_xml)
        # 5번 shadow 는 1x1 표 칸에 사업명 + 제목이 모두 들어가고 오른쪽 · 아래 짙은 남색(#1F3864) 굵은 선
        self.assertNotIn("<hp:container", sec_xml)
        bf_by_id = {el.attrib["id"]: el for el in hdr.findall(".//hh:borderFills/hh:borderFill", NS)}
        shadow_tbls = []
        for tbl in sec.findall(".//hp:tbl", NS):
            if tbl.attrib["rowCnt"] == "1" and tbl.attrib["colCnt"] == "1":
                tc = tbl.find("./hp:tr/hp:tc", NS)
                bf = bf_by_id[tc.attrib["borderFillIDRef"]]
                rb = bf.find("hh:rightBorder", NS)
                bb = bf.find("hh:bottomBorder", NS)
                if (rb.attrib["color"] == "#1F3864" and rb.attrib["width"] == "2.0 mm"
                        and bb.attrib["color"] == "#1F3864" and bb.attrib["width"] == "2.0 mm"):
                    shadow_tbls.append(tc)
        self.assertEqual(len(shadow_tbls), 1, "5번 shadow 1x1 그림자 표가 없음")
        shadow_texts = [t.text or "" for t in shadow_tbls[0].findall(".//hp:t", NS)]
        self.assertEqual(shadow_texts, ["[사업명]", "[보고 제목]"])
        # 5번 이름 줄에서 2쪽으로 넘김(4개씩 두 쪽)
        p5 = [p for p in sec.findall("./hp:p", NS)
              if "5. 그림자 상자 (shadow)" in "".join(t.text or "" for t in p.findall(".//hp:t", NS))]
        self.assertEqual(len(p5), 1)
        self.assertEqual(p5[0].attrib.get("pageBreak"), "1")

    def test_a_type_7_files_unchanged_from_fixed_sha256(self):
        for key in A_FORMS:
            with self.subTest(form=key):
                got = hashlib.sha256((FORMS / f"{key}.hwpx").read_bytes()).hexdigest()
                self.assertEqual(got, A_FORM_SHA256[key], f"A형 {key}.hwpx SHA-256 이 고정값과 다름")

    def test_action_c_reflection_location_in_note_col_and_minutes_c_center_align(self):
        # 고침 6 : action_c 반영 위치는 비고 칸에 있음
        with zipfile.ZipFile(FORMS / "action_c.hwpx") as z:
            sec = ET.fromstring(z.read("Contents/section0.xml").decode("utf-8"))
        tables = sec.findall(".//hp:tbl", NS)
        action_tbl = tables[-1]
        data_row = action_tbl.findall("./hp:tr", NS)[2]
        tcs = data_row.findall("./hp:tc", NS)
        action_col_text = " ".join(t.text or "" for t in tcs[2].findall(".//hp:t", NS))
        note_col_text = " ".join(t.text or "" for t in tcs[6].findall(".//hp:t", NS))
        self.assertNotIn("반영 위치", action_col_text)
        self.assertIn("[쪽 · 도면 번호]", note_col_text)

        # 고침 7 : minutes_c 업무분장 표 수행사 칸은 모두 가운데 정렬
        with zipfile.ZipFile(FORMS / "minutes_c.hwpx") as z:
            hdr = ET.fromstring(z.read("Contents/header.xml").decode("utf-8"))
            sec = ET.fromstring(z.read("Contents/section0.xml").decode("utf-8"))
        align_by_para = {
            p.attrib["id"]: p.find("hh:align", NS).attrib["horizontal"]
            for p in hdr.findall(".//hh:paraProperties/hh:paraPr", NS)
        }
        duty_tbl = None
        for tbl in sec.findall(".//hp:tbl", NS):
            txt = " ".join(t.text or "" for t in tbl.findall(".//hp:t", NS))
            if "○ 주관" in txt and "△ 협조" in txt:
                duty_tbl = tbl
                break
        self.assertIsNotNone(duty_tbl, "업무분장 표를 찾지 못함")
        for tr in duty_tbl.findall("./hp:tr", NS)[1:]:
            tcs = tr.findall("./hp:tc", NS)
            for tc in tcs[1:]:
                for p in tc.findall(".//hp:p", NS):
                    self.assertEqual(align_by_para[p.attrib["paraPrIDRef"]], "CENTER")


if __name__ == "__main__":
    unittest.main()
