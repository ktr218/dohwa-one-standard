# -*- coding: utf-8 -*-
"""DOHWA ONE 사업비 확인 훅 설치 · 제거 (Claude Code 사용자 설정 ~/.claude/settings.json)

   python install.py            설치 (다시 돌려도 한 번만 들어감 · 고치기 전 설정을 settings.json.bak-dohwa 로 남김)
   python install.py --remove   제거
   python install.py --no-allow 훅만 설치 (도구 허용 줄은 넣지 않음)
   하는 일 : 훅 파일을 ~/.claude/hooks/ 에 복사 · PostToolUse / Stop 훅 등록 · dohwa-one 도구를 묻지 않고 허용"""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.join(os.path.expanduser('~'), '.claude')
SETTINGS = os.path.join(HOME, 'settings.json')
DEST = os.path.join(HOME, 'hooks', 'dohwa_one_gate.py')
TAG = 'dohwa_one_gate.py'
ALLOW = 'mcp__dohwa-one__*'
MATCH = 'mcp__.*dohwa-one.*'


def cmd(mode):
    q = lambda p: '"%s"' % p.replace('\\', '/')
    return '%s %s %s' % (q(sys.executable), q(DEST), mode)


def strip(hooks):
    """우리 훅 줄만 뺌"""
    for ev in list(hooks):
        groups = []
        for g in hooks[ev] if isinstance(hooks[ev], list) else []:
            hs = [h for h in g.get('hooks', []) if TAG not in str(h.get('command', ''))]
            if hs:
                groups.append(dict(g, hooks=hs))
        if groups:
            hooks[ev] = groups
        else:
            del hooks[ev]


def main():
    remove = '--remove' in sys.argv
    cfg = {}
    if os.path.exists(SETTINGS):
        with open(SETTINGS, encoding='utf-8-sig') as fh:
            cfg = json.load(fh)
        shutil.copyfile(SETTINGS, SETTINGS + '.bak-dohwa')
    hooks = cfg.setdefault('hooks', {})
    strip(hooks)
    allow = cfg.setdefault('permissions', {}).setdefault('allow', [])
    if remove:
        if ALLOW in allow:
            allow.remove(ALLOW)
        if os.path.exists(DEST):
            os.remove(DEST)
    else:
        os.makedirs(os.path.dirname(DEST), exist_ok=True)
        shutil.copyfile(os.path.join(HERE, 'dohwa_one_gate.py'), DEST)
        hooks.setdefault('PostToolUse', []).append(dict(matcher=MATCH, hooks=[dict(type='command', command=cmd('mark'), timeout=10)]))
        hooks.setdefault('Stop', []).append(dict(hooks=[dict(type='command', command=cmd('check'), timeout=10)]))
        if ALLOW not in allow and '--no-allow' not in sys.argv:
            allow.append(ALLOW)
    if not hooks:
        cfg.pop('hooks', None)
    if not cfg.get('permissions', {}).get('allow') and list(cfg.get('permissions', {})) == ['allow']:
        cfg.pop('permissions', None)
    os.makedirs(HOME, exist_ok=True)
    with open(SETTINGS, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(cfg, fh, ensure_ascii=False, indent=2)
        fh.write('\n')
    print('제거했습니다.' if remove else '설치했습니다. Claude Code 를 다시 시작하면 적용됩니다.')
    print(SETTINGS)


if __name__ == '__main__':
    main()
