"""只做声音：旁白 + 笔尖/马克笔/贴纸拟音，默认没有 BGM。
输入：voice/lines.json、voice/out/*.wav、timing.json、events.json
输出：out/mix.wav（48 kHz 立体声，−14 LUFS 由 mux.sh 统一处理）
用法：LIB=<库路径> "$LIB/.venv/bin/python" mix.py
"""
import json, os, sys
import numpy as np, soundfile as sf, soxr

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get('LIB') or os.path.abspath(os.path.join(HERE, '..'))
sys.path.insert(0, LIB)
from core.audio.sfx import SR, bp, lp, hp, add, compress, limit, click, whoosh

TL = json.load(open(os.path.join(HERE, 'timing.json'), encoding='utf-8'))
EVJ = json.load(open(os.path.join(HERE, 'events.json'), encoding='utf-8'))
DUR = float(TL['dur']); N = int(DUR * SR); EV = EVJ['ev']
CUE = [e for e in EV if e['type'] == 'cue']
LINES = json.load(open(os.path.join(HERE, 'voice', 'lines.json'), encoding='utf-8'))
DURJ = json.load(open(os.path.join(HERE, 'voice', 'out', 'dur.json'), encoding='utf-8'))
rng = np.random.default_rng(31)
tt = np.arange(N) / SR
rms = lambda x: float(np.sqrt(np.mean(np.square(x)) + 1e-12))
db = lambda x: 20 * np.log10(float(np.abs(x)) + 1e-12)

def smooth(x, sec):
    k = max(1, int(sec * SR)); return np.convolve(x, np.ones(k) / k, 'same')

# ---------------- 旁白 ----------------
vo = np.zeros(N); vmask = np.zeros(N)
for L in LINES:
    lid = L['id']; t0 = TL['lines'].get(lid)
    if t0 is None:
        continue
    p = os.path.join(HERE, 'voice', 'out', lid + '.wav')
    if not os.path.exists(p):
        continue
    x, sr = sf.read(p, dtype='float32')
    if x.ndim > 1:
        x = x.mean(1)
    if sr != SR:
        x = soxr.resample(x, sr, SR)
    i = int(t0 * SR); n = min(len(x), N - i)
    if n <= 0:
        continue
    vo[i:i + n] += x[:n]; vmask[i:i + n] = 1
vo = hp(vo, 90)
vo = compress(vo / (np.abs(vo).max() + 1e-9) * 0.9, thr=0.22, ratio=3.0, att=0.003, rel=0.12)
duck = smooth(np.maximum(vmask, np.roll(vmask, int(0.12 * SR))), 0.15)

# ---------------- 笔尖拟音（由画面上的笔画事件驱动） ----------------
def activity(kind):
    a = np.zeros(N); pw = np.zeros(N)
    for e in EV:
        if e['type'] != kind:
            continue
        i0 = max(0, int(e['t'] * SR)); i1 = min(N, int((e['t'] + max(e['d'], 0.03)) * SR))
        if i1 <= i0:
            continue
        n = i1 - i0; env = np.ones(n); r = min(n // 3, int(0.012 * SR))
        if r > 0:
            env[:r] = np.linspace(0, 1, r); env[-r:] = np.linspace(1, 0, r)
        a[i0:i1] += env; pw[i0:i1] += env * e.get('pan', 0)
    pan = np.where(a > 1e-6, pw / np.maximum(a, 1e-6), 0)
    return smooth(1 - np.exp(-a * 0.9), 0.02), smooth(pan, 0.02)

def scratch_noise(lo, hi, grain_hz, depth, seed):
    r = np.random.default_rng(seed); x = bp(r.standard_normal(N), lo, hi, 2)
    g = lp(np.abs(r.standard_normal(N)), grain_hz, 1); g = g / (np.percentile(g, 95) + 1e-9)
    return x * ((1 - depth) + depth * g)

def wobble(rate, seed):
    r = np.random.default_rng(seed)
    ph = np.cumsum(rate * (1 + 0.35 * lp(r.standard_normal(N), 3, 1) * 8) / SR) * 2 * np.pi
    return 0.55 + 0.45 * np.abs(np.sin(ph))

def pan_st(x, pan):
    th = (pan + 1) * np.pi / 4; return np.stack([x * np.cos(th), x * np.sin(th)], 1)

foley = np.zeros((N, 2))
for kind, (lo, hi, gh, dep, rate, pw, g, sd) in {
        'pen': (2400, 6500, 900, 0.85, 6, 1.0, 0.070, 1),
        'write': (2000, 6000, 700, 0.9, 11, 1.5, 0.080, 3),
        'marker': (700, 3200, 300, 0.6, 14, 2.0, 0.058, 5)}.items():
    lv, pn = activity(kind)
    foley += pan_st(scratch_noise(lo, hi, gh, dep, sd) * wobble(rate, sd + 1) ** pw * lv, pn * 0.6) * g
for e in EV:
    if e['type'] in ('pen', 'write') and e['d'] >= 0.12:
        add(foley, hp(click(pitch=0.55 + rng.random() * 0.2, v=1.0), 1500) * 0.016, e['t'], 1.0, e.get('pan', 0) * 0.6)
foley *= (1 - 0.5 * duck)[:, None]
room = lp(rng.standard_normal(N), 500, 2) * 0.004
foley += np.stack([room, np.roll(room, 997)], 1)

# 贴纸、翻页、收尾：纸与空气
for c in CUE:
    if c.get('name') == 'photo':
        add(foley, lp(whoosh(0.55, 1.0), 3000) * 0.042, c['t'], 1.0, 0.15)
    elif c.get('name') == 'cover':
        add(foley, lp(whoosh(0.9, 1.0), 2600) * 0.03, c['t'], 1.0, -0.1)
    elif c.get('name') == 'done':
        add(foley, lp(whoosh(1.4, 1.0), 2200) * 0.026, c['t'], 1.0, 0.0)

# ---------------- 平衡：旁白高出拟音约 14 dB，没有音乐 ----------------
spk = vmask > 0
f_rms = rms(foley[spk].mean(1)) if spk.any() else rms(foley.mean(1))
v_rms = rms(vo[spk]) if spk.any() else rms(vo)
vg = (f_rms * 10 ** (19 / 20)) / (v_rms + 1e-9)
mix = foley + np.stack([vo * vg, vo * vg], 1)
print(f'voice - pens (RMS while speaking): {db(rms(vo[spk]) * vg) - db(rms(foley[spk])):.1f} dB' if spk.any() else 'no voice detected')
mix = np.stack([limit(compress(mix[:, c], thr=0.35, ratio=2.0)) for c in (0, 1)], 1)
mix *= np.clip((DUR - tt) / 0.25, 0, 1)[:, None]
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
sf.write(os.path.join(HERE, 'out', 'mix.wav'), mix.astype(np.float32), SR)
print('mix', mix.shape, 'peak', round(float(np.abs(mix).max()), 3))
