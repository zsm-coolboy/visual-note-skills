"""content.json 硬规则检查：块数、图标不重复、字数上限、真素材块数、片尾 CREDITS。
用法：python3 scripts/check_content.py <项目>/content.json
退出码 0 = 通过；1 = 有问题（逐条打印）。
"""
import json, sys

LIM = {
    'cover':   {'head': 9, 'sub': 18},
    'photo':   {'cap': 16, 'note': 24},
    'point':   {'head': 8, 'line': 16},
    'stat':    {'num': 6, 'unit': 18, 'note': 22},
    'list':    {'head': 16, 'item': 16},
    'quote':   {'text': 30},
    'checklist': {'head': 8, 'item': 15},
}

PUNCT = set('，。、；：？！…—·「」『』（）()《》〈〉,.;:?!\'"“”‘’—-~·　 ')

def chars(s):
    return len([c for c in str(s) if not c.isspace() and c not in PUNCT])

def main(path):
    C = json.load(open(path, encoding='utf-8'))
    B = C.get('blocks') or []
    bad = []
    if not (6 <= len(B) <= 9):
        bad.append(f'块数 {len(B)}：应在 6–9 之间')

    icons, seen_here = [], []
    for i, b in enumerate(B, 1):
        t = b.get('type')
        if t == 'cover':
            for k in (b.get('icons') or [])[:3]:
                icons.append((i, k))
        elif b.get('icon'):
            icons.append((i, b['icon']))

    dup = {}
    for i, k in icons:
        if k in dup:
            bad.append(f'图标重复：{k}（第 {dup[k]} 块和第 {i} 块）')
        else:
            dup[k] = i

    for i, b in enumerate(B, 1):
        t = b.get('type')
        L = LIM.get(t)
        if not L:
            bad.append(f'第 {i} 块类型未知：{t}')
            continue
        if t == 'cover':
            for line in str(b.get('head', '')).split('\n'):
                if chars(line) > L['head']:
                    bad.append(f'第 {i} 块标题某行 {chars(line)} 字 > {L["head"]}')
            if chars(b.get('sub', '')) > L['sub']:
                bad.append(f'第 {i} 块副标题 {chars(b["sub"])} 字 > {L["sub"]}')
        elif t == 'photo':
            for k in ('cap', 'note'):
                if chars(b.get(k, '')) > L[k]:
                    bad.append(f'第 {i} 块 {k} {chars(b[k])} 字 > {L[k]}')
        elif t == 'point':
            if chars(b.get('head', '')) > L['head']:
                bad.append(f'第 {i} 块关键词 {chars(b["head"])} 字 > {L["head"]}')
            for j, ln in enumerate(b.get('lines') or [], 1):
                if chars(ln) > L['line']:
                    bad.append(f'第 {i} 块第 {j} 条要点 {chars(ln)} 字 > {L["line"]}')
        elif t == 'stat':
            if chars(b.get('num', '')) > L['num']:
                bad.append(f'第 {i} 块数字 {chars(b["num"])} 字符 > {L["num"]}')
            for k in ('unit', 'note'):
                if chars(b.get(k, '')) > L[k]:
                    bad.append(f'第 {i} 块 {k} {chars(b[k])} 字 > {L[k]}')
        elif t == 'list':
            for j, it in enumerate(b.get('items') or [], 1):
                if chars(it) > L['item']:
                    bad.append(f'第 {i} 块第 {j} 条 {chars(it)} 字 > {L["item"]}')
        elif t == 'quote':
            if chars(b.get('text', '')) > L['text']:
                bad.append(f'第 {i} 块便签 {chars(b["text"])} 字 > {L["text"]}')
        elif t == 'checklist':
            for j, it in enumerate(b.get('items') or [], 1):
                if chars(it) > L['item']:
                    bad.append(f'第 {i} 块第 {j} 条 {chars(it)} 字 > {L["item"]}')
            if not b.get('credits'):
                bad.append(f'第 {i} 块缺 credits（片尾必须列素材来源）')

    photos = [b for b in B if b.get('type') == 'photo']
    if len(photos) < 2:
        bad.append(f'真实素材主块 {len(photos)} 个：至少 2 个 photo 块，真素材占比才会 ≥ 40%')
    for i, b in enumerate(B, 1):
        if b.get('type') == 'photo' and not b.get('img'):
            bad.append(f'第 {i} 块 photo 没有 img')

    if bad:
        print(f'FAIL {path}')
        for x in bad:
            print(' -', x)
        sys.exit(1)
    print(f'PASS {path}  块 {len(B)} / 图标 {len(icons)} / photo {len(photos)}')

if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit('用法: python3 check_content.py <content.json>')
    main(sys.argv[1])
