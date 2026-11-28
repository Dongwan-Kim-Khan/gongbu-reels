# -*- coding: utf-8 -*-
"""화면이 문장을 바꾸는 시각(voice.cues.json의 start)과 실제로 그 문장을 말하기 시작한 시각(whisper)을 비교한다.
사용:  python engine/sync_check.py <장면 폴더> [<장면 폴더> ...]
0.6초 넘게 어긋난 문장만 'OFF'로 알려 준다. 거짓 경보 두 가지는 걸러 낸다.
 - 문장이 가나·한자로 시작: 한국어 whisper가 못 받아 적어 뒤의 한국어 단어를 '시작'으로 잡는다 → 건너뜀.
 - 쉼 위에 찍힘: whisper가 단어 시작을 앞 쉼의 시작에 붙인다. 화면 전환이 그 쉼의 끝(실제 소리 시작)에 있으면 맞는 것.
"""
import difflib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from align import silences  # noqa: E402
from common import Scene, load_whisper, utf8_console  # noqa: E402

norm = lambda s: re.sub(r"[^가-힣0-9A-Za-z]", "", s)


def check(model, sc):
    cj = json.load(open(sc.cues, encoding="utf-8"))
    segs, _ = model.transcribe(str(sc.voice), language="ko", word_timestamps=True, beam_size=5)
    chars, times = [], []
    for s in segs:
        for w in s.words:
            for ch in norm(w.word):
                chars.append(ch)
                times.append(w.start)
    ref, bounds = "", []
    for c in cj["cues"]:
        bounds.append(len(ref))
        ref += norm(c["text"])
    sm = difflib.SequenceMatcher(None, ref, "".join(chars), autojunk=False)
    m = {}
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            m[a + k] = b + k
    sil = silences(sc.voice)
    res = []
    for i, c in enumerate(cj["cues"]):
        t = None
        for k in range(bounds[i], min(bounds[i] + 6, len(ref))):  # 문장 첫 6글자 안에서 처음 맞는 글자
            if k in m:
                t = times[m[k]]
                break
        res.append({"cue": i + 1, "screen": c["start"], "voice": None if t is None else round(t, 2),
                    "diff": None if t is None else round(c["start"] - t, 2), "text": c["text"][:24]})
    for r, c in zip(res, cj["cues"]):
        if r["diff"] is None or abs(r["diff"]) <= 0.6:
            continue
        first = c["text"].strip()[:1]
        if "぀" <= first <= "ヿ" or "一" <= first <= "鿿":
            r["note"] = "가나·한자로 시작 — 한국어 whisper로는 못 잼"
        elif any(abs(s0 - r["voice"]) <= 0.3 and s1 - 0.25 <= r["screen"] <= s1 + 0.1 for s0, s1 in sil):
            r["note"] = "쉼 끝에 맞춤(whisper가 쉼 시작을 찍음) — 정상"
    bad = [r for r in res if r["diff"] is not None and abs(r["diff"]) > 0.6 and "note" not in r]
    skipped = [r["cue"] for r in res if "note" in r]
    if bad:
        print(sc.name, "OFF " + ", ".join(f"#{r['cue']} 화면{r['screen']:.1f} 목소리{r['voice']:.1f} ({r['diff']:+.1f}s)" for r in bad))
    else:
        print(sc.name, "OK" + (f" (거짓 경보 거름 #{skipped})" if skipped else ""))
    json.dump(res, open(sc.dir / "_check" / "sync_report.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return not bad


def main():
    utf8_console()
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    model = load_whisper()
    ok = True
    for folder in sys.argv[1:]:
        sc = Scene(folder)
        sc.check.mkdir(exist_ok=True)
        ok = check(model, sc) and ok
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
