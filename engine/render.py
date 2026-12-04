# -*- coding: utf-8 -*-
"""HTML 모션그래픽 장면을 프레임 단위로 찍어 MP4로 만든다(목소리 + 효과음 + 배경음악 선택).

사용:  python engine/render.py <장면 폴더> [--preview] [--workers 1] [--fps 30] [--height 1920] [--out 파일.mp4]
- 목소리(voice.mp3)·문장 시각(voice.cues.json)·단어 시각(voice.words.json)이 장면 폴더에 있으면 자동으로 쓴다.
- 결과: <장면>/result.mp4.  --preview면 2초마다 1장 찍어 <장면>/_check/sheet.png 만 만든다(빠른 확인용).
- 장면은 window.__ready / __duration / __setCues / __setWords / __seek 를 따라야 한다(kit.js가 만들어 줌).
  __seek(t)가 t만으로 화면을 정하므로, 프레임을 구간으로 나눠 브라우저 여러 개가 동시에 찍어도 된다(--workers, 기본 1).
- 브라우저: Playwright 크로미움 → 없으면 엣지 → 없으면 크롬 순서로 찾는다. RENDER_BROWSER=msedge 처럼 정할 수도 있다.
  RENDER_GPU=1이면 크로미움에 GPU 플래그를 켠다(docs/speed_tips.md). 기본은 끔.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from multiprocessing import Process
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import BGM_DIR, SFX_DIR, Scene, ensure_sfx, utf8_console  # noqa: E402

BASE_ARGS = ["--disable-gpu-vsync", "--autoplay-policy=no-user-gesture-required"]


def gpu_args():
    if os.environ.get("RENDER_GPU", "0") != "1":
        return []
    angle = {"win32": "d3d11", "darwin": "metal"}.get(sys.platform)
    return ["--enable-gpu", "--ignore-gpu-blocklist", "--enable-gpu-rasterization"] + ([f"--use-angle={angle}"] if angle else [])


def launch(p, quiet=False):
    """쓸 수 있는 브라우저를 순서대로 찾는다. 엣지·크롬은 따로 플래그 없이도 보통 GPU로 그린다."""
    want = os.environ.get("RENDER_BROWSER")
    order = [want] if want else ["chromium", "msedge", "chrome"]
    errs = []
    for ch in order:
        try:
            if ch == "chromium":
                return p.chromium.launch(args=BASE_ARGS + gpu_args())
            return p.chromium.launch(channel=ch, args=BASE_ARGS)
        except Exception as e:
            errs.append(f"{ch}: {str(e).splitlines()[0][:100]}")
    raise SystemExit("영상을 찍을 브라우저를 못 찾았어요.\n  " + "\n  ".join(errs) +
                     "\n해결: python -m playwright install chromium  (또는 엣지·크롬 설치)")


def open_page(p, url, cues_path):
    b = launch(p)
    pg = b.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url, wait_until="load", timeout=90000)
    pg.wait_for_function("window.__ready === true", timeout=90000)
    if cues_path:
        cues_path = Path(cues_path)
        wpath = cues_path.with_name(cues_path.name.replace(".cues.json", ".words.json"))
        if wpath.exists() and pg.evaluate("typeof window.__setWords === 'function'"):
            pg.evaluate("w => window.__setWords(w)", json.load(open(wpath, encoding="utf-8")))
        starts = [c["start"] for c in json.load(open(cues_path, encoding="utf-8"))["cues"]]
        pg.evaluate("s => window.__setCues(s)", starts)
    return b, pg, errs


def video_args(height):
    w = round(height * 9 / 16 / 2) * 2
    return ["-vf", f"scale={w}:{height}:flags=lanczos", "-c:v", "libx264", "-preset", os.environ.get("X264_PRESET", "fast"),
            "-crf", os.environ.get("X264_CRF", "20"), "-pix_fmt", "yuv420p"]


def worker(url, cues, fps, i0, i1, seg, threads, log_every, height):
    from playwright.sync_api import sync_playwright
    utf8_console()
    with sync_playwright() as p:
        b, pg, errs = open_page(p, url, cues)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-i", "-",
               *video_args(height), "-threads", str(threads), "-r", str(fps), str(seg)]
        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        t0 = time.time()
        for i in range(i0, i1):
            pg.evaluate("t => window.__seek(t)", i / fps)
            ff.stdin.write(pg.screenshot(type="jpeg", quality=92))
            if log_every and (i - i0) % log_every == 0:
                print(f"  프레임 {i - i0}/{i1 - i0} ({time.time() - t0:.0f}초)", flush=True)
        ff.stdin.close()
        ff.wait()
        b.close()
        if errs:
            print(f"  [{Path(seg).stem}] 페이지 오류: {errs[:2]}", flush=True)


def find_bgm(scene_dir, bgm):
    if not bgm or not bgm.get("name"):
        return None
    for d in (scene_dir, BGM_DIR):
        f = Path(d) / f"{bgm['name']}.mp3"
        if f.exists():
            return f
    print(f"  배경음악 '{bgm['name']}.mp3'를 못 찾아서 빼고 만들어요(장면 폴더나 engine/bgm/에 두면 들어가요).", flush=True)
    return None


def audio_args(dur, audio, bgm_file, bgm, sfx, k):
    """입력 0번은 영상. 소리 입력과 filter_complex를 돌려준다. 배경음악은 말할 때 자동으로 줄어든다."""
    cmd, fc, mix, narl = [], [], [], "[nar]"
    if audio:
        cmd += ["-i", str(audio)]
        fc.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,apad[nar]")
        k += 1
    if bgm_file:
        cmd += ["-stream_loop", "-1", "-i", str(bgm_file)]
        g = float(bgm.get("gain", 0.13))
        fo = max(0.0, dur - 1.6)
        fc.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{dur:.3f},volume={g},"
                  f"afade=t=in:d=0.6,afade=t=out:st={fo:.3f}:d=1.6[bg]")
        k += 1
        if audio:
            fc.append("[nar]asplit=2[narm][key]")
            narl = "[narm]"
            fc.append("[bg][key]sidechaincompress=threshold=0.02:ratio=5:attack=15:release=350[bgd]")
            mix.append("[bgd]")
        else:
            mix.append("[bg]")
    if audio:
        mix.insert(0, narl)
    for j, e in enumerate(sfx):
        f = SFX_DIR / f"{e['name']}.wav"
        if not f.exists() or e["t"] >= dur:
            continue
        cmd += ["-i", str(f)]
        ms = int(e["t"] * 1000)
        fc.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,volume={0.5 * float(e.get('gain', 1)):.3f},"
                  f"adelay={ms}|{ms}[s{j}]")
        mix.append(f"[s{j}]")
        k += 1
    if mix:
        # 리미터는 -1.5 dBFS(0.84)에서 막고 자동 레벨(level)은 끈다. alimiter 기본값(level=enabled)은 막은 소리를
        # 다시 0 dBFS까지 키워서, AAC로 바꾼 뒤 최고점이 0 dB를 넘는다. 앞의 +0.45 dB는 예전 설정
        # (limit=0.95 + 자동 레벨이 1/0.95배 키움)과 같은 크기를 내려고 넣는다.
        fc.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:dropout_transition=0,"
                  f"volume=0.45dB,alimiter=limit=0.84:level=disabled,apad[aout]")
    return cmd, fc, mix


def main():
    utf8_console()
    ap = argparse.ArgumentParser()
    ap.add_argument("scene", help="장면 폴더 (예: examples/환율_기초)")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--audio", help="목소리 mp3 (기본: 장면/voice.mp3)")
    ap.add_argument("--cues", help="문장 시각 json (기본: 장면/voice.cues.json)")
    ap.add_argument("--out", help="결과 mp4 (기본: 장면/result.mp4)")
    ap.add_argument("--preview", action="store_true", help="2초마다 1장 찍어 _check/sheet.png만")
    ap.add_argument("--height", type=int, default=1920, help="결과 영상 세로 픽셀(기본 1920 = 1080x1920)")
    ap.add_argument("--workers", type=int, default=int(os.environ.get("RENDER_WORKERS", "1")))
    a = ap.parse_args()
    sc = Scene(a.scene)
    if not sc.html.exists():
        sys.exit(f"index.html이 없어요: {sc.html}")
    audio = Path(a.audio) if a.audio else (sc.voice if sc.voice.exists() else None)
    cues = Path(a.cues) if a.cues else (sc.cues if sc.cues.exists() else None)
    out = Path(a.out).resolve() if a.out else sc.result
    url = sc.html.as_uri() + "?render=1"
    if not a.preview:
        ensure_sfx()

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b, pg, errs = open_page(p, url, cues)
        sfx = pg.evaluate("window.__sfx || []") or []
        bgm = pg.evaluate("window.__bgm || null")
        dur = float(pg.evaluate("window.__duration"))
        print(f"{sc.name}: 길이 {dur:.1f}초, 페이지 오류 {len(errs)}개" + (f" {errs[:2]}" if errs else ""), flush=True)
        if a.preview:
            shots = []
            t = 0.5
            sc.check.mkdir(exist_ok=True)
            while t < dur:
                pg.evaluate("t => window.__seek(t)", t)
                fn = sc.check / f"pv_{t:05.1f}.png"
                pg.screenshot(path=str(fn))
                shots.append(fn)
                t += 2.0
            b.close()
            from PIL import Image, ImageDraw
            ims = [Image.open(s).convert("RGB").resize((270, 480)) for s in shots]
            cols = 6
            rows = (len(ims) + cols - 1) // cols
            sheet = Image.new("RGB", (cols * 270, rows * 480), "black")
            for i, im in enumerate(ims):
                ImageDraw.Draw(im).text((8, 6), f"{0.5 + 2 * i:.1f}s", fill=(255, 0, 255))
                sheet.paste(im, ((i % cols) * 270, (i // cols) * 480))
            sheet.save(sc.check / "sheet.png")
            print(f"미리보기 시트: {sc.check / 'sheet.png'}", flush=True)
            return
        b.close()

    out.parent.mkdir(parents=True, exist_ok=True)
    n = int(round(dur * a.fps))
    w = max(1, min(a.workers, n // (a.fps * 3) or 1))
    tmp = Path(tempfile.mkdtemp(prefix="gongbu_render_"))
    t0 = time.time()
    try:
        bounds = [round(n * k / w) for k in range(w + 1)]
        segs = [tmp / f"seg{k:02d}.mp4" for k in range(w)]
        threads = max(1, (os.cpu_count() or 4) // max(w, 2))
        print(f"  프레임 {n}장, 브라우저 {w}개로 찍어요", flush=True)
        procs = [Process(target=worker, args=(url, str(cues) if cues else None, a.fps, bounds[k], bounds[k + 1], str(segs[k]),
                                              threads, a.fps * 10 if k == 0 else 0, a.height)) for k in range(w)]
        for pr in procs:
            pr.start()
        for pr in procs:
            pr.join()
        bad = [k for k, pr in enumerate(procs) if pr.exitcode != 0 or not segs[k].exists()]
        if bad:
            sys.exit(f"프레임 찍기 실패(구간 {bad}). 위의 오류를 확인하세요.")
        lst = tmp / "list.txt"
        lst.write_text("".join(f"file '{s.as_posix()}'\n" for s in segs), encoding="utf-8")
        video = tmp / "video.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(video)], check=True)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video)]
        acmd, fc, mix = audio_args(dur, audio, find_bgm(sc.dir, bgm), bgm, sfx, 1)
        cmd += acmd
        print(f"  소리: 목소리={'있음' if audio else '없음'} 배경음악={(bgm or {}).get('name') or '없음'} 효과음={len(sfx)}개", flush=True)
        if mix:
            cmd += ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k"]
        else:
            cmd += ["-c:v", "copy"]
        cmd += ["-t", f"{dur:.3f}", "-movflags", "+faststart", str(out)]
        subprocess.run(cmd, check=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"완성: {out} ({os.path.getsize(out) // 1024} KB, {time.time() - t0:.0f}초, 브라우저 {w}개)", flush=True)


if __name__ == "__main__":
    main()
