# -*- coding: utf-8 -*-
"""엔진 스크립트들이 같이 쓰는 것: 레포 위치, 장면 폴더 파일 이름, 글자 깨짐 방지, whisper 모델 불러오기."""
import os
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parent
REPO = ENGINE.parent
MODELS = REPO / "models"
SFX_DIR = ENGINE / "sfx"
BGM_DIR = ENGINE / "bgm"
SFX_NAMES = ["whoosh", "swish", "pop", "tick", "boom", "riser", "ding", "blip", "thud", "glitch"]

# 모델 위치: 따로 정하지 않으면 레포 안 models/ 에 둔다(지우기 쉽게).
os.environ.setdefault("SUPERTONIC_CACHE_DIR", str(MODELS / "supertonic3"))
WHISPER_DIR = Path(os.environ.get("WHISPER_MODEL_DIR", str(MODELS / "whisper-small")))
WHISPER_SIZE = os.environ.get("WHISPER_SIZE", "small")


def _find_ffmpeg():
    """FFmpeg를 막 설치하면 이미 열려 있던 터미널·AI 앱은 새 PATH를 모른다. 흔한 설치 위치를 찾아 PATH 앞에 붙인다."""
    import glob
    import shutil
    if shutil.which("ffmpeg"):
        return
    home = Path.home()
    cands = []
    if sys.platform == "win32":
        la = Path(os.environ.get("LOCALAPPDATA", home / "AppData" / "Local"))
        cands += [la / "Microsoft" / "WinGet" / "Links"]
        cands += [Path(p) for p in glob.glob(str(la / "Microsoft" / "WinGet" / "Packages" / "*FFmpeg*" / "*" / "bin"))]
        cands += [Path(p) for p in glob.glob("C:/ffmpeg*/bin")] + [Path("C:/ProgramData/chocolatey/bin")]
    else:
        cands += [Path("/opt/homebrew/bin"), Path("/usr/local/bin"), Path("/usr/bin")]
    for d in cands:
        if (d / ("ffmpeg.exe" if sys.platform == "win32" else "ffmpeg")).exists():
            os.environ["PATH"] = str(d) + os.pathsep + os.environ.get("PATH", "")
            return


_find_ffmpeg()


def utf8_console():
    """윈도우 콘솔(cp949)에서 한글·기호 출력이 깨지거나 멈추지 않게 한다."""
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


class Scene:
    """장면 폴더 하나. 안에 script.json, index.html이 있고, 만들면서 voice.mp3 등이 생긴다."""

    def __init__(self, folder):
        self.dir = Path(folder).resolve()
        if not self.dir.is_dir():
            sys.exit(f"장면 폴더가 없어요: {self.dir}")
        self.script = self.dir / "script.json"
        self.html = self.dir / "index.html"
        self.voice = self.dir / "voice.mp3"
        self.cues = self.dir / "voice.cues.json"
        self.words = self.dir / "voice.words.json"
        self.result = self.dir / "result.mp4"
        self.check = self.dir / "_check"
        self.name = self.dir.name


def whisper_threads():
    return int(os.environ.get("ALIGN_THREADS", max(2, (os.cpu_count() or 4) // 2)))


def load_whisper(threads=None, allow_download=True):
    """faster-whisper 모델을 불러온다. 순서: 레포 models/ → 컴퓨터의 Hugging Face 캐시 → (없으면) models/ 로 내려받기."""
    from faster_whisper import WhisperModel
    kw = dict(device="cpu", compute_type="int8", cpu_threads=threads or whisper_threads())
    if (WHISPER_DIR / "model.bin").exists():
        return WhisperModel(str(WHISPER_DIR), **kw)
    try:
        return WhisperModel(WHISPER_SIZE, local_files_only=True, **kw)
    except Exception:
        pass
    if not allow_download:
        raise FileNotFoundError("whisper 모델이 없어요")
    print(f"whisper '{WHISPER_SIZE}' 모델을 처음 한 번 내려받아요(약 480MB)...", flush=True)
    from faster_whisper import download_model
    WHISPER_DIR.mkdir(parents=True, exist_ok=True)
    download_model(WHISPER_SIZE, output_dir=str(WHISPER_DIR))
    return WhisperModel(str(WHISPER_DIR), **kw)


def ensure_sfx(quiet=False):
    """효과음 wav가 없으면 make_sfx.py로 만든다(몇 초)."""
    if all((SFX_DIR / f"{n}.wav").exists() for n in SFX_NAMES):
        return
    import subprocess
    if not quiet:
        print("효과음 파일이 없어서 먼저 만들어요...", flush=True)
    subprocess.run([sys.executable, str(SFX_DIR / "make_sfx.py")], check=True)
