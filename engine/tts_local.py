# -*- coding: utf-8 -*-
"""로컬 TTS(Supertonic 3, CPU)로 장면 내레이션을 만든다. 인터넷·요금 없이 내 컴퓨터에서 돈다.

사용:  python engine/tts_local.py <장면 폴더> [--voice M1] [--speed 1.1] [--workers 1]
목소리: M1~M5(남), F1~F5(여). M3는 문장 끝을 짧게 끊는 버릇이 있어 아래 끝소리 검사로 다시 뽑는다.

- script.json의 cues를 문장으로 쪼개 뽑는다. --workers 2 이상이면 프로세스 여러 개로 나눠 동시에 뽑는다(docs/speed_tips.md).
- cue에 "tts" 필드가 있으면 그 글을 읽는다(숫자·영어·기호를 한글로 풀어 쓴 읽기용). 없으면 "text".
  예) {"text": "1달러 = 1,300원", "tts": "일 달러에 천삼백 원"}
- 조각마다 앞뒤 무음을 깎고, 끝소리(-20dB → -45dB로 줄어드는 시간)가 15ms 이하면 '말 끝이 잘림'으로 보고
  속도를 바꿔 최대 3번 더 뽑아 가장 긴 것을 쓴다.
- 결과: <장면>/voice.mp3 (-16 LUFS), <장면>/voice.cues.json (문장 시작 시각 = 이어 붙인 위치).
  그다음 align.py로 실제 말 시각을 맞춘다.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Scene, utf8_console  # noqa: E402  (SUPERTONIC_CACHE_DIR 기본값도 여기서 정해짐)

LEAD, PIECE_GAP, CUE_GAP = 0.25, 0.14, 0.38
_tts, _styles = None, {}


def _init(threads):
    global _tts
    from supertonic import TTS
    _tts = TTS(auto_download=False, intra_op_num_threads=threads, inter_op_num_threads=1)


def _trim(y, sr):
    import numpy as np
    a = np.abs(y)
    if a.max() <= 0:
        return y
    thr = a.max() * 10 ** (-45 / 20)
    idx = np.where(a > thr)[0]
    pad = int(0.03 * sr)
    return y[max(0, idx[0] - pad): min(len(y), idx[-1] + pad)]


def _tail_ms(y, sr):
    """마지막 큰 소리(최대 -20dB)에서 -45dB 아래로 떨어질 때까지 걸린 시간(ms). 짧으면 귀에 '뚝 끊김'."""
    import numpy as np
    hop = int(0.005 * sr)
    n = len(y) // hop
    if n < 4:
        return 0.0
    rms = np.sqrt(np.mean(y[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms / rms.max())
    loud = np.where(db > -20)[0]
    if not len(loud):
        return 0.0
    last = loud[-1]
    after = np.where(db[last:] < -45)[0]
    end = last + (after[0] if len(after) else n - last)
    return (end - last) * 5.0


def _job(args):
    voice, key, text, steps, speed = args
    import numpy as np
    if voice not in _styles:
        _styles[voice] = _tts.get_voice_style(voice)
    sr = _tts.sample_rate
    best = None
    for sp in [speed, speed * 0.94, speed * 1.05, speed * 0.9]:
        wav, _ = _tts.synthesize(text, voice_style=_styles[voice], lang="ko", total_steps=steps, speed=sp)
        y = _trim(np.asarray(wav, dtype="float32").reshape(-1), sr)
        t = _tail_ms(y, sr)
        if best is None or t > best[1]:
            best = (y, t, sp)
        if t > 15:
            break
    return key, best[0], best[1], best[2], sr


def split_sentences(s):
    parts = [p.strip() for p in re.split(r"(?<=[.?!…])\s+", s.strip()) if p.strip()]
    return parts or [s.strip()]


def model_ok():
    d = Path(os.environ["SUPERTONIC_CACHE_DIR"])
    need = [d / "onnx" / f for f in ("duration_predictor.onnx", "text_encoder.onnx", "vector_estimator.onnx",
                                     "vocoder.onnx", "tts.json", "unicode_indexer.json")]
    return all(p.exists() for p in need) and (d / "voice_styles").is_dir()


def main():
    utf8_console()
    ap = argparse.ArgumentParser()
    ap.add_argument("scene", help="장면 폴더 (예: examples/환율_기초)")
    ap.add_argument("--voice", default="M1")
    ap.add_argument("--speed", type=float, default=1.1)
    ap.add_argument("--steps", type=int, default=10)
    # 기본 1개(조용한 설정). 빠르게: --workers 4 (모델이 프로세스마다 약 400MB씩 메모리에 올라가서 4개 넘게는 권하지 않음)
    ap.add_argument("--workers", type=int, default=int(os.environ.get("TTS_WORKERS", "1")))
    a = ap.parse_args()
    sc = Scene(a.scene)

    if not model_ok():
        sys.exit(f"Supertonic 모델이 없어요({os.environ['SUPERTONIC_CACHE_DIR']}).\n"
                 f"먼저 실행: python engine/install.py models")

    import numpy as np
    import soundfile as sf
    cues = json.load(open(sc.script, encoding="utf-8"))["cues"]
    jobs = []
    for ci, c in enumerate(cues):
        for pi, p in enumerate(split_sentences(c.get("tts") or c["text"])):
            jobs.append((a.voice, (ci, pi), p, a.steps, a.speed))
    jobs.sort(key=lambda j: -len(j[2]))
    workers = max(1, min(a.workers, len(jobs)))
    threads = max(1, (os.cpu_count() or 4) // max(2, workers))
    t0 = time.time()
    print(f"{sc.name}: 문장 조각 {len(jobs)}개를 목소리 {a.voice}로 읽는 중 (프로세스 {workers}개 × 스레드 {threads})", flush=True)
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(threads,)) as ex:
        res = {r[0]: r for r in ex.map(_job, jobs)}
    sr = next(iter(res.values()))[4]

    parts, starts, cur = [np.zeros(int(LEAD * sr), "float32")], [], LEAD
    weak = []
    for ci, c in enumerate(cues):
        starts.append(round(cur, 2))
        keys = sorted(k for k in res if k[0] == ci)
        for j, k in enumerate(keys):
            y, tail = res[k][1], res[k][2]
            if tail <= 15:
                weak.append(f"{ci + 1}번 문장 {k[1] + 1}조각 끝소리 {tail:.0f}ms")
            parts.append(y)
            cur += len(y) / sr
            gap = PIECE_GAP if j < len(keys) - 1 else CUE_GAP
            parts.append(np.zeros(int(gap * sr), "float32"))
            cur += gap
    parts.append(np.zeros(int(0.6 * sr), "float32"))
    full = np.concatenate(parts)
    dur = len(full) / sr
    wav_path = sc.dir / "voice.tmp.wav"
    sf.write(wav_path, full, sr)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path),
                    "-af", "loudnorm=I=-16:TP=-2:LRA=11", "-ar", "44100", "-ac", "1", "-b:a", "160k", str(sc.voice)], check=True)
    wav_path.unlink()
    json.dump({"cues": [{"text": c["text"], "start": s} for c, s in zip(cues, starts)], "audio": sc.voice.name,
               "audio_duration": round(dur, 2), "tts": {"engine": "supertonic3", "voice": a.voice, "speed": a.speed}},
              open(sc.cues, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{sc.name}: 목소리 {dur:.1f}초 ({a.voice} x{a.speed}), {time.time() - t0:.0f}초 걸림 → {sc.voice}")
    if weak:
        print("끝소리 짧음(귀로 확인, 문장 끝을 '-요.'로 바꾸거나 다른 목소리로):", "; ".join(weak))


if __name__ == "__main__":
    main()
