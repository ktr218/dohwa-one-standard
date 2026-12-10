# -*- coding: utf-8 -*-
"""DOHWA ONE 사업비 확인 훅 (Claude Code)

   답에 사업비 금액이 있는데 그 금액이 이 대화에서 DOHWA ONE 도구(dohwa-one)가 낸 값이 아니면 답을 막고 다시 계산하게 한다.
   - mark  (PostToolUse) : dohwa-one 도구 결과에 나온 금액을 대화별 파일에 적어 둔다
   - check (Stop)        : 마지막 답의 금액을 적어 둔 금액과 맞춰 본다
   도구로 계산한 값이 아닌 금액(받은 자료의 금액 등)은 답에 「DOHWA ONE 도구로 계산한 값이 아님」이라고 밝히면 통과한다.
   파이썬 표준 라이브러리만 쓴다. 훅이 실패해도 답을 막지 않는다(끝 코드 0)."""
import json
import os
import re
import sys
import tempfile

KEY = re.compile(r'사업비|공사비|제경비|감리비|설계비|보상비')
WON = re.compile(r'(?<![\d,.])(\d{1,3}(?:,\d{3})+|\d{7,})\s*원')                    # 28,496,469,418원
UNIT = re.compile(r'(?<![\d,.])(\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)\s*(조|억|백만|천만|만|천)\s*원')   # 284.96억원 · 28,496백만원
SCALE = {'조': 10 ** 12, '억': 10 ** 8, '천만': 10 ** 7, '백만': 10 ** 6, '만': 10 ** 4, '천': 10 ** 3}
NUM = re.compile(r'(?<![\d.])\d{1,3}(?:,\d{3})+(?!\d|\.\d)|(?<![\d.])\d{7,}(?!\d|\.\d)')    # 뒤따르는 쉼표 · 마침표는 문장 부호일 수 있음 (JSON 의 다음 칸)
WAIVER = re.compile(r'DOHWA\s*ONE\s*도구로\s*계산한\s*값이\s*아님')
MIN_WON = 1000000                                                                    # 100만원 미만은 보지 않음 (단가 · 예시 숫자)
REASON = ('답에 있는 사업비 금액({bad})이 이 대화에서 DOHWA ONE 도구가 낸 값과 다릅니다. '
          'dohwa-one 의 cost_report(또는 rough_cost)를 불러 계산하고, 결과의 금액을 고치지 말고 그대로 쓰십시오. '
          '여러 시설의 합계도 직접 더하지 말고 cost_report 에 시설을 함께 넣어 받습니다. '
          '도구로 계산할 수 없는 금액(받은 자료에 적힌 금액 등)이면 그 금액 옆에 「DOHWA ONE 도구로 계산한 값이 아님」과 출처를 적으십시오.')


def store(session):
    name = re.sub(r'[^A-Za-z0-9_-]', '', str(session or ''))[:80] or 'nosession'
    return os.path.join(tempfile.gettempdir(), 'dohwa_one_gate_%s.json' % name)


def load(session):
    try:
        with open(store(session), encoding='utf-8') as fh:
            v = json.load(fh)
        return set(int(x) for x in v) if isinstance(v, list) else set()
    except (OSError, ValueError, TypeError):
        return set()


def numbers(text):
    """글 안의 큰 숫자(100만 이상) 모음 — 도구 결과에서"""
    out = set()
    for m in NUM.finditer(text):
        n = int(m.group(0).replace(',', ''))
        if n >= MIN_WON:
            out.add(n)
    return out


def mark(data):
    resp = data.get('tool_response', data.get('tool_result'))
    if resp is None:                                               # 결과 칸 이름이 다른 판 : 입력(tool_input)만 빼고 통째로 봄
        resp = {k: v for k, v in data.items() if k != 'tool_input'}
    text = resp if isinstance(resp, str) else json.dumps(resp, ensure_ascii=False)
    text = text.replace('\\n', ' ')
    seen = load(data.get('session_id')) | numbers(text)
    with open(store(data.get('session_id')), 'w', encoding='utf-8') as fh:
        json.dump(sorted(seen)[-5000:], fh)


def claims(text):
    """답 안의 금액 → [(적힌 글, 원 값, 허용 오차)]"""
    out = []
    for m in WON.finditer(text):
        n = int(m.group(1).replace(',', ''))
        if n >= MIN_WON:
            out.append((m.group(0), n, 0))
    for m in UNIT.finditer(text):
        raw = m.group(1).replace(',', '')
        dec = len(raw.split('.')[1]) if '.' in raw else 0
        scale = SCALE[m.group(2)]
        n = float(raw) * scale
        if n >= MIN_WON:
            out.append((m.group(0), n, scale * 10 ** -dec))        # 반올림 · 버림 한 자리까지
    return out


def check(data):
    if data.get('stop_hook_active'):
        return None                                                # 한 번 돌려보낸 뒤에는 막지 않음 (되풀이 방지)
    text = str(data.get('last_assistant_message') or '')
    if not text or not KEY.search(text) or WAIVER.search(text):
        return None
    seen = load(data.get('session_id'))
    bad = []
    for shown, n, tol in claims(text):
        if not any(abs(n - s) <= tol for s in seen):
            bad.append(shown)
    if not bad:
        return None
    return dict(decision='block', reason=REASON.format(bad=' · '.join(dict.fromkeys(bad))[:200]))


def main(argv):
    mode = argv[1] if len(argv) > 1 else ''
    try:
        data = json.loads(sys.stdin.buffer.read().decode('utf-8', 'replace') or '{}')
        if not isinstance(data, dict):
            return 0
        if mode == 'mark':
            mark(data)
        elif mode == 'check':
            out = check(data)
            if out:
                sys.stdout.buffer.write(json.dumps(out, ensure_ascii=False).encode('utf-8'))
    except Exception:                                              # 훅 고장이 답을 막지 않게
        return 0
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
