# -*- coding: utf-8 -*-
"""설치 도우미. INSTALL.md가 이 스크립트를 단계별로 부른다.

사용:  python engine/install.py check                 무엇이 준비됐고 무엇이 빠졌는지 한 줄씩 보여 준다
       python engine/install.py models                목소리 모델(Supertonic 3, 약 385MB)·받아쓰기 모델(whisper small, 약 480MB)을 models/에 받는다
       python engine/install.py sfx                   효과음 10종을 직접 합성한다(몇 초)
       python engine/install.py skill --app claude    스킬을 .claude/skills/gongbu-reels/ 에 복사(클로드 코드)
       python engine/install.py skill --app antigravity  스킬을 .agents/skills/gongbu-reels/ 에 복사(안티그래비티)
       python engine/install.py skill --app both      두 곳 다
"""
import argparse
import importlib
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import REPO, SFX_DIR, SFX_NAMES, WHISPER_DIR, ensure_sfx, load_whisper, utf8_console  # noqa: E402

SKILL_SRC = REPO / "skills" / "gongbu-reels"
SKILL_DST = {"claude": REPO / ".claude" / "skills" / "gongbu-reels", "antigravity": REPO / ".agents" / "skills" / "gongbu-reels"}
def _py():
    """안내 문구에 쓸 지금 파이썬 경로(레포 안 .venv면 짧게)."""
    try:
        return str(Path(sys.executable).resolve().relative_to(REPO))
    except ValueError:
        return f'"{sys.executable}"'


PKGS = [("supertonic", "supertonic"), ("faster_whisper", "faster-whisper"), ("playwright", "playwright"),
        ("numpy", "numpy"), ("soundfile", "soundfile"), ("PIL", "Pillow")]


def supertonic_dir():
    return Path(os.environ["SUPERTONIC_CACHE_DIR"])


def supertonic_ok():
    d = supertonic_dir()
    need = [d / "onnx" / f for f in ("duration_predictor.onnx", "text_encoder.onnx", "vector_estimator.onnx",
                                     "vocoder.onnx", "tts.json", "unicode_indexer.json")]
    return all(p.exists() for p in need) and (d / "voice_styles" / "M1.json").exists()


def whisper_ok():
    try:
        load_whisper(threads=1, allow_download=False)
        return True
    except Exception:
        return False


def browser_ok():
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return None
    want = os.environ.get("RENDER_BROWSER")
    with sync_playwright() as p:
        for ch in ([want] if want else ["chromium", "msedge", "chrome"]):
            try:
                b = p.chromium.launch(**({} if ch == "chromium" else {"channel": ch}))
                b.close()
                return ch
            except Exception:
                continue
    return None


def cmd_check(_):
    rows, essential_ok = [], True

    def row(ok, name, detail, fix=""):
        nonlocal essential_ok
        rows.append(("OK " if ok else "없음") + f"  {name}: {detail}" + ("" if ok or not fix else f"\n        → {fix}"))
        if not ok:
            essential_ok = False

    v = sys.version_info
    row(v >= (3, 10), "파이썬", f"{v.major}.{v.minor}.{v.micro} ({sys.executable})", "파이썬 3.10 이상(3.12 권장)을 설치하세요")
    for exe in ("ffmpeg", "ffprobe"):
        p = shutil.which(exe)
        row(bool(p), exe, p or "PATH에서 못 찾음", "FFmpeg를 설치하고 터미널(또는 AI 앱)을 새로 여세요")
    for mod, pip_name in PKGS:
        try:
            m = importlib.import_module(mod)
            row(True, f"패키지 {pip_name}", getattr(m, "__version__", "있음"))
        except Exception as e:
            row(False, f"패키지 {pip_name}", f"못 불러옴 ({str(e)[:60]})", f"{_py()} -m pip install -r requirements.txt")
    ch = browser_ok()
    row(bool(ch), "영상 찍을 브라우저", ch or "크로미움·엣지·크롬 모두 못 엶", f"{_py()} -m playwright install chromium")
    row(supertonic_ok(), "목소리 모델(Supertonic 3)", str(supertonic_dir()), f"{_py()} engine/install.py models")
    row(whisper_ok(), "받아쓰기 모델(whisper small)", str(WHISPER_DIR) + " 또는 Hugging Face 캐시", f"{_py()} engine/install.py models")
    sfx_ok = all((SFX_DIR / f"{n}.wav").exists() for n in SFX_NAMES)
    row(sfx_ok, "효과음 10종", str(SFX_DIR), f"{_py()} engine/install.py sfx")
    skills = [k for k, d in SKILL_DST.items() if (d / "SKILL.md").exists()]
    rows.append(("OK " if skills else "안내") + f"  스킬 복사: {', '.join(skills) if skills else '아직 안 함'}"
                + ("" if skills else "\n        → python engine/install.py skill --app claude (또는 antigravity)"))
    print("\n".join(rows))
    print("\n준비 끝" if essential_ok else "\n빠진 것이 있어요. → 표시된 명령을 실행한 뒤 다시 check 하세요.")
    return 0 if essential_ok else 1


def cmd_models(_):
    if supertonic_ok():
        print(f"목소리 모델 이미 있음: {supertonic_dir()}")
    else:
        print(f"목소리 모델(Supertonic 3, 약 385MB)을 받는 중 → {supertonic_dir()}", flush=True)
        from supertonic.loader import download_model
        supertonic_dir().parent.mkdir(parents=True, exist_ok=True)
        download_model(supertonic_dir())
        print("목소리 모델 받음" if supertonic_ok() else "목소리 모델 받기 실패: 인터넷 연결을 확인하고 다시 실행하세요")
    if whisper_ok():
        print("받아쓰기 모델 이미 있음")
    else:
        print(f"받아쓰기 모델(whisper small, 약 480MB)을 받는 중 → {WHISPER_DIR}", flush=True)
        load_whisper(threads=1, allow_download=True)
        print("받아쓰기 모델 받음")
    return 0 if supertonic_ok() and whisper_ok() else 1


def cmd_sfx(_):
    for n in SFX_NAMES:
        (SFX_DIR / f"{n}.wav").unlink(missing_ok=True)
    ensure_sfx(quiet=True)
    return 0


def cmd_skill(a):
    targets = ["claude", "antigravity"] if a.app == "both" else [a.app]
    for k in targets:
        dst = SKILL_DST[k]
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(SKILL_SRC, dst)
        print(f"스킬 복사: {dst}")
    return 0


def main():
    utf8_console()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    sub.add_parser("models")
    sub.add_parser("sfx")
    s = sub.add_parser("skill")
    s.add_argument("--app", choices=["claude", "antigravity", "both"], required=True)
    a = ap.parse_args()
    sys.exit({"check": cmd_check, "models": cmd_models, "sfx": cmd_sfx, "skill": cmd_skill}[a.cmd](a))


if __name__ == "__main__":
    main()
