"""全片时间轴：每句旁白的起点、字幕 cue、逐字变黄的时间点。
读 voice/lines.json + voice/out/dur.json + voice/out/words.json（asr_check 产出）
写 timing.json（块时间）、subs.json（逐字时间）、subs.srt，并把 content.json 的 dur 改成实际片长。

lines.json 每个元素就是一句字幕：
  [{"id":"v01","text":"这一页笔记，只讲一件事。","en":"One page, one thing.","voice":"zh-CN-XiaoxiaoNeural","rate":"+6%"}]
"text" 用于字幕与画面；"say" 可给出真正朗读的写法（数字、缩写）；"en" 可选，写了就双行字幕。
"""
import json, os, sys, re

HERE = os.path.dirname(os.path.abspath(__file__))
LEAD = 0.9          # 开场留白（第一句之前）
GAP = 0.42          # 句与句之间的呼吸
TAIL = 7.0          # 最后一句结束到片尾（含总结清单）
PUNCT = set('，。、；：？！…—·「」『』（）()《》〈〉,.;:?!\'"“”‘’—-~·　 ')

def clean(s):
    return ''.join(ch for ch in str(s) if ch not in PUNCT and not ch.isspace())

def load(p, default):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else default

def main():
    lines = load(os.path.join(HERE, 'voice', 'lines.json'), [])
    if not lines:
        sys.exit('voice/lines.json 缺失：先写旁白，每行一句。')
    dur = load(os.path.join(HERE, 'voice', 'out', 'dur.json'), {})
    words = load(os.path.join(HERE, 'voice', 'out', 'words.json'), {})
    missing = [L['id'] for L in lines if L['id'] not in dur]
    if missing:
        sys.exit('voice/out 里缺少音频：%s（先跑 tts_zh.py / tts.py）' % ', '.join(missing))

    out = []
    cursor = LEAD
    for i, L in enumerate(lines):
        lid, text = L['id'], L.get('text', '')
        d = float(dur[lid])
        t0, t1 = cursor, cursor + d
        nxt = cursor + d + GAP
        # 字幕 cue：不比语音短，至少 1.8 s，且不压到下一句
        c1 = max(t0 + 1.8, t1 + 0.6)
        out.append({'id': lid, 'zh': text, 'en': L.get('en', ''), 't0': round(t0, 3), 't1': round(c1, 3), 't1_voice': round(t1, 3)})
        cursor = nxt

    # 字幕之间的重叠收一下：cue 不超过下一句起点 -0.12
    for i in range(len(out) - 1):
        out[i]['t1'] = round(min(out[i]['t1'], out[i + 1]['t0'] - 0.12), 3)

    # 逐字时间：优先用 whisper 的词时间戳
    for L in out:
        disp = [c for c in clean(L['zh'])]
        toks = words.get(L['id'], [])
        spoken, tmap = [], []
        for w, s, e in toks:
            cs = [c for c in clean(w)]
            if not cs:
                continue
            step = (e - s) / len(cs)
            for k, c in enumerate(cs):
                spoken.append(c)
                tmap.append(s + step * k)
        if disp and len(spoken) == len(disp):
            chars = [{'c': c, 't': round(L['t0'] + t, 3)} for c, t in zip(disp, tmap)]
        else:
            # 回退：按字重分配（标点给停顿权重，避免整句死板均分）
            span = max(0.4, L['t1_voice'] - L['t0'])
            w, j = [], 0
            for ch in str(L['zh']):
                if ch in PUNCT or ch.isspace():
                    if w: w[-1] += 1.6
                    continue
                w.append(1.0); j += 1
            if len(w) != len(disp): w = [1.0] * max(1, len(disp))
            total = sum(w) or 1.0
            acc, chars = 0.0, []
            for c, ww in zip(disp, w):
                chars.append({'c': c, 't': round(L['t0'] + span * (acc / total), 3)})
                acc += ww
        L['chars'] = chars

    film = round(out[-1]['t1_voice'] + TAIL, 2)

    # timing.json：块按 line id 取起点
    json.dump({'dur': film, 'lines': {L['id']: L['t0'] for L in out}},
              open(os.path.join(HERE, 'timing.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    # subs.json：渲染用（去掉 t1_voice）
    sub = {'dur': film, 'lines': [{k: L[k] for k in ('id', 'zh', 'en', 't0', 't1', 'chars')} for L in out]}
    json.dump(sub, open(os.path.join(HERE, 'subs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    # srt（双语）
    def ts(x):
        h, r = divmod(max(0, x), 3600); m, s = divmod(r, 60)
        return f'{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}'
    with open(os.path.join(HERE, 'subs.srt'), 'w', encoding='utf-8') as f:
        for i, L in enumerate(out, 1):
            f.write(f"{i}\n{ts(L['t0'])} --> {ts(L['t1'])}\n{L['zh']}\n")
            if L['en']:
                f.write(L['en'] + '\n')
            f.write('\n')

    # content.json 的 dur 跟随实际片长（片尾清单在 dur-6.6 开始）
    cpath = os.path.join(HERE, 'content.json')
    if os.path.exists(cpath):
        C = json.load(open(cpath, encoding='utf-8'))
        C['dur'] = film
        json.dump(C, open(cpath, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    for L in out:
        wps = len([c for c in clean(L['zh'])]) / max(0.1, L['t1_voice'] - L['t0'])
        print(f"{L['id']}  {L['t0']:5.2f}-{L['t1_voice']:5.2f}  字幕 {L['t0']:.2f}-{L['t1']:.2f}  {wps:.1f} 字/秒")
    print('片长 %.2f s' % film)

if __name__ == '__main__':
    main()
