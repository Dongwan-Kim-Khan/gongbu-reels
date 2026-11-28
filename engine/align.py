# -*- coding: utf-8 -*-
"""내레이션(voice.mp3)을 faster-whisper(로컬, small)로 받아 적어, 문장 시작 시각과 단어 시각을 '실제로 말한 시각'으로 맞춘다.
그래야 화면의 단어가 그 말을 하는 순간에 뜬다(무음 길이로 경계를 추측하면 쉼표에서 오래 쉴 때 몇 초씩 어긋난다).

사용:  python engine/align.py <장면 폴더>          -> voice.cues.json(start = 실제 문장 시작), voice.words.json
       python engine/align.py <장면 폴더> --dry    -> 파일은 안 쓰고 결과만 출력
words.json: [{"cue": 문장 번호(0부터), "w": 대본 기준 어절, "t0": 시작초, "t1": 끝초}]

보강: whisper가 가끔 30초 창 하나를 통째로 건너뛰거나 한 문장 단어를 한 점에 뭉쳐 찍는다.
→ 1차(대본 힌트 포함) 결과에서 문장별로 '맞은 글자 비율'과 '뭉침'을 재고, 나쁜 문장이 있으면
  무음 지점에서 20초 안쪽으로 잘라(clip_timestamps) 한 번 더 받아 적어 문장마다 더 나은 쪽을 쓴다.
"""
import bisect
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Scene, load_whisper, utf8_console  # noqa: E402

norm = lambda s: re.sub(r"[^가-힣0-9A-Za-z぀-ヿ一-鿿]", "", s)  # 가나·한자도 남긴다: 한국어 whisper가 못 받아 적어도 앞뒤 한국어 단어 사이로 시각이 채워짐
is_ja = lambda ch: "぀" <= ch <= "ヿ" or "一" <= ch <= "鿿"


def silences(mp3):
    sl = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(mp3), "-af", "silencedetect=noise=-35dB:d=0.15", "-f", "null", "-"],
                        capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    return list(zip(map(float, re.findall(r"silence_start: ([\d.]+)", sl)), map(float, re.findall(r"silence_end: ([\d.]+)", sl))))


def duration(mp3):
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(mp3), "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", log)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def main():
    utf8_console()
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    sc = Scene(args[0])
    dry = "--dry" in sys.argv
    cues = json.load(open(sc.script, encoding="utf-8"))["cues"]
    if not sc.voice.exists():
        sys.exit(f"목소리 파일이 없어요: {sc.voice}  (먼저 tts_local.py)")
    mp3 = str(sc.voice)
    dur = duration(mp3)
    sil = silences(mp3)

    # 대본 글자 -> (문장, 어절)
    ref = ""
    tokens = []  # (문장, 어절 원문, 대본 글자 시작, 끝)
    for ci, c in enumerate(cues):
        for tok in c["text"].split():
            n = norm(tok)
            if not n:
                continue
            tokens.append((ci, tok, len(ref), len(ref) + len(n)))
            ref += n
    cue_rng = {}
    for ci, tok, s, e in tokens:
        a, b = cue_rng.get(ci, (s, e))
        cue_rng[ci] = (min(a, s), max(b, e))

    model = load_whisper()

    def heard(**kw):
        """받아 적은 글자와 그 글자의 시작·끝(단어 안에서 글자 위치만큼 나눔)"""
        segs, _ = model.transcribe(mp3, language="ko", word_timestamps=True, beam_size=5, condition_on_previous_text=False, **kw)
        hc, ht0, ht1 = [], [], []
        for s in segs:
            for w in s.words:
                cs = norm(w.word)
                for k, ch in enumerate(cs):
                    hc.append(ch)
                    ht0.append(w.start + (w.end - w.start) * k / max(1, len(cs)))
                    ht1.append(w.start + (w.end - w.start) * (k + 1) / max(1, len(cs)))
        return hc, ht0, ht1

    def place(hc, ht0, ht1):
        """대본 어절마다 시각을 매기고, 문장별 품질(맞은 비율, 뭉치면 깎음)을 돌려준다"""
        sm = difflib.SequenceMatcher(None, ref, "".join(hc), autojunk=False)
        mp = {}
        for a, b, n in sm.get_matching_blocks():
            for k in range(n):
                mp[a + k] = b + k
        known = sorted(mp)

        def t_at(i, end=False):
            """대본 글자 i의 시각. 맞는 글자가 없으면 앞뒤 맞은 글자 사이를 선형으로 채운다."""
            if i in mp:
                return (ht1 if end else ht0)[mp[i]]
            p = bisect.bisect_left(known, i)
            lo = known[p - 1] if p > 0 else None
            hi = known[p] if p < len(known) else None
            if lo is None and hi is None:
                return dur * i / max(1, len(ref))
            if lo is None:
                return ht0[mp[hi]]
            if hi is None:
                return ht1[mp[lo]]
            tl, th = ht1[mp[lo]], ht0[mp[hi]]
            return tl + (th - tl) * (i - lo) / (hi - lo)

        words = [{"cue": ci, "w": tok, "t0": round(t_at(s), 3), "t1": round(t_at(e - 1, True), 3)} for ci, tok, s, e in tokens]
        q = []
        for ci in range(len(cues)):
            a, b = cue_rng[ci]
            idx = [i for i in range(a, b) if not is_ja(ref[i])]  # 가나·한자는 한국어 whisper가 못 맞히니 빼고 잰다
            hit = [i for i in idx if i in mp]
            cov = len(hit) / max(1, len(idx))
            if len(idx) >= 6 and len(hit) >= 2 and ht1[mp[hit[-1]]] - ht0[mp[hit[0]]] < 0.04 * len(idx):
                cov *= 0.2  # 글자당 0.04초도 안 되면 한 점에 뭉친 것
            q.append(cov)
        return words, q, len(mp) / max(1, len(ref))

    words, q, matched = place(*heard(initial_prompt=" ".join(c["text"] for c in cues)[:400]))
    how = "whisper-small"
    if min(q) < 0.75 or matched < 0.9:
        # 무음 한가운데에서 20초 안쪽으로 자른다
        cuts = [(s0 + s1) / 2 for s0, s1 in sil if s1 - s0 >= 0.25 and 0.5 < (s0 + s1) / 2 < dur - 0.5]
        clips, st, cand = [], 0.0, None
        for c in cuts:
            if c - st > 20 and cand:
                clips += [round(st, 2), round(cand, 2)]
                st, cand = cand, None
            if c - st <= 20:
                cand = c
        clips += [round(st, 2), round(dur, 2)]
        w2, q2, m2 = place(*heard(clip_timestamps=clips))
        pick = [1 if q2[ci] > q[ci] else 0 for ci in range(len(cues))]
        words = [w for ci in range(len(cues)) for w in (w2 if pick[ci] else words) if w["cue"] == ci]
        print(f"{sc.name}: 1차 문장별 {[round(x, 2) for x in q]} → 잘라서 다시 {[round(x, 2) for x in q2]}, "
              f"바꾼 문장 {[i for i, p in enumerate(pick) if p]}", flush=True)
        q = [max(a, b) for a, b in zip(q, q2)]
        matched = max(matched, m2)
        how = f"whisper-small+clips({sum(pick)} cues)"

    # whisper는 앞 쉼을 다음 단어에 붙이곤 한다 → 단어 시작이 무음 구간 안이면 무음 끝(실제 소리 시작)으로 민다
    for w in words:
        for s0, s1 in sil:
            if s0 - 0.02 <= w["t0"] + 0.25 and w["t0"] < s1 - 0.05 and s1 < w["t1"] - 0.05:
                w["t0"] = round(s1, 3)
                break
        for s0, s1 in sil:  # 단어 전체가 무음 안에 놓였으면(쉼 위에 찍힘) 무음 끝으로 옮긴다
            if s0 - 0.02 <= w["t0"] and w["t1"] <= s1 + 0.02 and s1 - s0 > 0.3:
                d = w["t1"] - w["t0"]
                w["t0"] = round(s1, 3)
                w["t1"] = round(s1 + d, 3)
                break
        for s0, s1 in sil:  # 단어 끝이 무음 안으로 길게 늘어졌으면 무음 시작으로 당긴다
            if s0 < w["t1"] <= s1 + 0.02 and s0 > w["t0"]:
                w["t1"] = round(s0, 3)
                break
    starts = []
    for ci in range(len(cues)):
        first = next(w for w in words if w["cue"] == ci)
        starts.append(round(float(max(0.0, first["t0"] - 0.08)), 2))
    for i in range(1, len(starts)):  # 순서가 꼬이면 바로잡는다
        if starts[i] <= starts[i - 1]:
            starts[i] = round(starts[i - 1] + 0.3, 2)
    bad = [i for i, x in enumerate(q) if x < 0.6]
    print(f"{sc.name}: {dur:.1f}s, {len(words)} words, match {matched:.0%}, cue starts {starts}"
          + (f"  ※ 아직 약한 문장 {bad}: 귀로 확인" if bad else ""), flush=True)
    if not dry:
        json.dump({"cues": [{"text": c["text"], "start": s} for c, s in zip(cues, starts)], "audio": sc.voice.name,
                   "audio_duration": round(dur, 2), "aligned": how, "match_ratio": round(matched, 3)},
                  open(sc.cues, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump(words, open(sc.words, "w", encoding="utf-8"), ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main()
