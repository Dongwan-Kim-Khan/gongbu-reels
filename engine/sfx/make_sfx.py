# -*- coding: utf-8 -*-
"""효과음을 직접 합성한다(다운로드·저작권 걱정 없음). 결과: sfx/<이름>.wav (48kHz mono)
whoosh 카메라 이동 / swish 짧은 전환 / pop 글자·아이콘 등장 / tick 숫자·타임라인 눈금 / boom 강조 한 방
riser 긴장 올리기 / ding 정리·결론 / blip 8비트 효과(픽셀 스타일) / thud 도장·낙하 / glitch 반전
"""
import numpy as np, wave, os
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)

def save(name, x, peak=0.8):
    x = np.asarray(x, dtype=np.float64)
    x = x / (np.max(np.abs(x)) + 1e-9) * peak
    with wave.open(os.path.join(HERE, name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())

def t(d): return np.arange(int(SR * d)) / SR
def env(n, a, r):  # attack/release in samples, exponential tail
    e = np.ones(n); a = max(1, int(a)); e[:a] = np.linspace(0, 1, a)
    e *= np.exp(-np.linspace(0, r, n)); return e

def lowpass(x, cutoff):  # one-pole, cutoff can be array
    y = np.zeros_like(x); c = np.broadcast_to(np.asarray(cutoff, dtype=float), x.shape)
    a = 1 - np.exp(-2 * np.pi * c / SR); acc = 0.0
    for i in range(len(x)): acc += a[i] * (x[i] - acc); y[i] = acc
    return y

def bandsweep(d, f0, f1, shape="rise-fall"):
    n = int(SR * d); noise = rng.standard_normal(n)
    f = np.geomspace(f0, f1, n)
    hp = noise - lowpass(noise, f * 0.6); y = lowpass(hp, f * 1.6)
    if shape == "rise-fall": e = np.sin(np.linspace(0, np.pi, n)) ** 1.5
    else: e = np.linspace(0, 1, n) ** 2
    return y * e

save("whoosh", bandsweep(0.55, 300, 4500))
save("swish", bandsweep(0.22, 900, 6000), 0.6)
tt = t(0.12); save("pop", np.sin(2 * np.pi * (900 - 2500 * tt) * tt) * env(len(tt), 40, 9), 0.7)
tt = t(0.03); save("tick", rng.standard_normal(len(tt)) * env(len(tt), 5, 12) + np.sin(2 * np.pi * 3200 * tt) * env(len(tt), 5, 14), 0.5)
tt = t(0.9); boom = np.sin(2 * np.pi * (70 - 25 * tt) * tt) * env(len(tt), 60, 5) + 0.3 * lowpass(rng.standard_normal(len(tt)), 400) * env(len(tt), 30, 9)
save("boom", boom, 0.9)
tt = t(1.6); riser = bandsweep(1.6, 200, 7000, "rise") + 0.4 * np.sin(2 * np.pi * (200 + 500 * tt ** 2) * tt) * (tt / 1.6) ** 2
save("riser", riser, 0.6)
tt = t(1.2); ding = sum(np.sin(2 * np.pi * f * tt) * g for f, g in [(1318.5, 1), (2637, .35), (3955, .15)]) * env(len(tt), 20, 6)
save("ding", ding, 0.55)
tt = t(0.14); sq = np.sign(np.sin(2 * np.pi * np.where(tt < 0.06, 880, 1320) * tt)); save("blip", sq * env(len(tt), 10, 4), 0.35)
tt = t(0.35); thud = np.sin(2 * np.pi * (120 - 80 * tt) * tt) * env(len(tt), 15, 14) + 0.5 * lowpass(rng.standard_normal(len(tt)), 900) * env(len(tt), 5, 30)
save("thud", thud, 0.85)
tt = t(0.4); g = rng.standard_normal(len(tt)); g = g * (np.sin(2 * np.pi * 37 * tt) > 0) + np.sign(np.sin(2 * np.pi * 180 * tt)) * 0.3 * (np.sin(2 * np.pi * 11 * tt) > 0)
save("glitch", g * env(len(tt), 5, 3), 0.4)
print("sfx:", sorted(f for f in os.listdir(HERE) if f.endswith(".wav")))
