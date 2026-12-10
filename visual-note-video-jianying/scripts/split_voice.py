#!/usr/bin/env python3
"""把剪映导出的一整轨旁白切成逐句音频（零依赖，只用标准库）。

用法：
  python scripts/split_voice.py --wav voice/jianying.wav --lines voice/lines.json --out voice/out

输出：
  voice/out/v01.wav … vNN.wav（16-bit PCM，原采样率）
  voice/out/dur.json  {"v01": 3.412, ...}   # timing.py / mix.py 直接读

切分逻辑：20 ms 窗算 RMS → 自适应阈值判静音 → 合并短停顿 → 段数多于句数就合并最短间隔，
少于句数就把最长段在最安静处劈开；最后按句数一一对应。
"""
import argparse, json, math, os, struct, wave

WIN = 0.02


def read_mono(path):
    with wave.open(path, 'rb') as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw != 2:
        raise SystemExit('只支持 16-bit PCM WAV；剪映导出选 WAV 48kHz/16bit')
    vals = struct.unpack('<%dh' % (len(raw) // 2), raw)
    if ch == 1:
        return list(vals), sr
    return [sum(vals[i:i + ch]) // ch for i in range(0, len(vals), ch)], sr


def windows(data, sr):
    k = max(1, int(sr * WIN))
    out = []
    for i in range(0, len(data) - k, k):
        seg = data[i:i + k]
        out.append((i, math.sqrt(sum(float(v) * v for v in seg) / k) + 1e-9))
    return k, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--wav', required=True)
    ap.add_argument('--lines', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--min-gap', type=float, default=0.10, help='小于这个秒数的停顿并进同一句')
    ap.add_argument('--thr-db', type=float, default=0.0, help='静音阈值（dBFS），默认按峰值 -38 dB 自适应')
    ap.add_argument('--timeline', default='', help='已知逐句时间轴 JSON（[{id,t0,t1}] 或 {id:{t0,t1}}），优先于静音切分')
    a = ap.parse_args()

    lines = json.load(open(a.lines, encoding='utf-8'))
    ids = [l['id'] for l in lines]
    n = len(ids)

    data, sr = read_mono(a.wav)

    # 已知真实时间轴：按 t0/t1 精确切片，避免静音阈值把句内停顿切碎或把两句粘连
    if a.timeline:
        tl = json.load(open(a.timeline, encoding='utf-8'))
        os.makedirs(a.out, exist_ok=True)
        dur = {}
        crash = False
        for j, lid in enumerate(ids):
            row = tl[j] if isinstance(tl, list) else tl[lid]
            if isinstance(row, dict):
                s, e = float(row['t0']), float(row['t1'])
            else:
                s, e = float(row[0]), float(row[1])
            s2 = max(0, int(s * sr) - int(sr * 0.02))
            e2 = min(len(data), int(e * sr) + int(sr * 0.02))
            pcm = struct.pack('<%dh' % (e2 - s2), *data[s2:e2])
            with wave.open(os.path.join(a.out, lid + '.wav'), 'wb') as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm)
            dur[lid] = round((e2 - s2) / sr, 3)
            if dur[lid] < 0.8:
                crash = True
        json.dump(dur, open(os.path.join(a.out, 'dur.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('按时间轴切出 %d 段 / 应为 %d 段' % (len(ids), n))
        for lid in ids:
            flag = '  <-- 偏短，建议重配这句' if dur[lid] < 0.8 else ''
            print('  %s  %.2fs%s' % (lid, dur[lid], flag))
        if crash:
            print('有偏短句：先回去重配这些句子，再重新走时间轴切分')
        return

    k, win = windows(data, sr)
    peak = max(w for _, w in win)
    thr_db = a.thr_db if a.thr_db else 20 * math.log10(peak) - 38
    thr = 10 ** (thr_db / 20.0)

    runs, i = [], 0
    while i < len(win):
        if win[i][1] > thr:
            s = i
            while i < len(win) and win[i][1] > thr:
                i += 1
            runs.append([s * k, min(len(data), i * k)])
        else:
            i += 1

    merged = []
    for r in runs:
        if merged and (r[0] - merged[-1][1]) / sr < a.min_gap:
            merged[-1][1] = r[1]
        else:
            merged.append(list(r))
    merged = [r for r in merged if (r[1] - r[0]) / sr > 0.15]

    while len(merged) > n:                      # 合并间隔最近的两段
        gaps = [(merged[i + 1][0] - merged[i][1], i) for i in range(len(merged) - 1)]
        _, gi = min(gaps)
        merged[gi][1] = merged[gi + 1][1]
        del merged[gi + 1]

    while len(merged) < n:                      # 把最长的段在最安静处劈开
        idx = max(range(len(merged)), key=lambda j: merged[j][1] - merged[j][0])
        s, e = merged[idx]
        ws, we = s // k, max(s // k + 1, e // k)
        mid = range(ws + int((we - ws) * 0.25), max(ws + 2, we - int((we - ws) * 0.25)))
        cut = min(mid, key=lambda j: win[j][1])
        merged[idx:idx + 1] = [[s, cut * k], [cut * k, e]]

    os.makedirs(a.out, exist_ok=True)
    pad = int(sr * 0.04)
    dur = {}
    for j, (s, e) in enumerate(merged):
        s2 = max(0, s - pad)
        e2 = min(len(data), e + pad)
        if j + 1 < len(merged):
            e2 = min(e2, merged[j + 1][0])
        pcm = struct.pack('<%dh' % (e2 - s2), *data[s2:e2])
        with wave.open(os.path.join(a.out, ids[j] + '.wav'), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm)
        dur[ids[j]] = round((e2 - s2) / sr, 3)

    json.dump(dur, open(os.path.join(a.out, 'dur.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('切出 %d 段 / 应为 %d 段' % (len(merged), n))
    for i, d in dur.items():
        flag = '  <-- 偏短，建议重配这句' if d < 0.8 else ''
        print('  %s  %.2fs%s' % (i, d, flag))
    if len(merged) != n:
        print('段数对不上：检查有没有漏读整句，或调 --min-gap / --thr-db 后重跑')


if __name__ == '__main__':
    main()
