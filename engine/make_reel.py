# -*- coding: utf-8 -*-
"""장면 하나를 한 번에: 목소리(TTS) → 말 시각 맞추기(align) → 프레임 렌더(효과음·배경음악 포함) → result.mp4
윈도우·맥 둘 다 같은 명령으로 돈다.

사용:  python engine/make_reel.py <장면 폴더> [--voice M1] [--speed 1.1] [--skip-tts] [--preview] [--out 파일.mp4]
       장면 폴더에는 script.json과 index.html이 있어야 한다.
       --skip-tts : 이미 만든 voice.mp3를 그대로 쓴다(대본을 안 바꾸고 화면만 고쳤을 때).
       --preview  : 마지막 단계에서 영상 대신 미리보기 시트(_check/sheet.png)만 만든다.
       --workers N: 렌더 브라우저 개수(기본 1). --tts-workers N: TTS 프로세스 개수(기본 1). docs/speed_tips.md 참고.
단계마다 다른 파이썬을 쓰려면 환경변수 TTS_PYTHON / ALIGN_PYTHON / RENDER_PYTHON (기본은 지금 파이썬).
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ENGINE = Path(__file__).resolve().parent
sys.path.insert(0, str(ENGINE))
from common import Scene, utf8_console  # noqa: E402


def run(step, py, args):
    print(f"\n=== {step} ===", flush=True)
    t0 = time.time()
    r = subprocess.run([py, "-X", "utf8", *args])
    if r.returncode != 0:
        sys.exit(f"'{step}' 단계에서 멈췄어요(종료 코드 {r.returncode}). 위의 메시지를 확인하세요.")
    print(f"({step} {time.time() - t0:.0f}초)", flush=True)


def main():
    utf8_console()
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("--voice", default="M1")
    ap.add_argument("--speed", default="1.1")
    ap.add_argument("--skip-tts", action="store_true")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--workers", default=os.environ.get("RENDER_WORKERS", "1"))
    ap.add_argument("--tts-workers", default=os.environ.get("TTS_WORKERS", "1"))
    a = ap.parse_args()
    sc = Scene(a.scene)
    for f in (sc.script, sc.html):
        if not f.exists():
            sys.exit(f"없는 파일: {f}")
    me = sys.executable
    tts_py = os.environ.get("TTS_PYTHON", me)
    align_py = os.environ.get("ALIGN_PYTHON", me)
    render_py = os.environ.get("RENDER_PYTHON", me)
    t0 = time.time()
    if not a.skip_tts or not sc.voice.exists():
        run("1/3 목소리 만들기", tts_py, [str(ENGINE / "tts_local.py"), str(sc.dir), "--voice", a.voice, "--speed", a.speed,
                                       "--workers", a.tts_workers])
        run("2/3 말 시각 맞추기", align_py, [str(ENGINE / "align.py"), str(sc.dir)])
    elif not sc.words.exists():
        run("2/3 말 시각 맞추기", align_py, [str(ENGINE / "align.py"), str(sc.dir)])
    else:
        print("목소리·시각은 이미 있는 것을 써요(--skip-tts).", flush=True)
    rargs = [str(ENGINE / "render.py"), str(sc.dir), "--workers", a.workers]
    if a.preview:
        rargs.append("--preview")
    if a.out:
        rargs += ["--out", a.out]
    run("3/3 영상 찍기" if not a.preview else "3/3 미리보기 시트", render_py, rargs)
    done = sc.check / "sheet.png" if a.preview else (Path(a.out).resolve() if a.out else sc.result)
    print(f"\n끝: {done}  (전체 {time.time() - t0:.0f}초)", flush=True)


if __name__ == "__main__":
    main()
