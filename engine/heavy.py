# -*- coding: utf-8 -*-
"""무거운 작업(TTS·align·render)을 컴퓨터 전체에서 동시에 SLOTS개까지만 돌리는 줄 세우기. (선택, docs/speed_tips.md)
릴스 여러 편을 동시에 만들 때(하위 에이전트 여러 개) 메모리가 모자라지 않게 앞 작업이 끝날 때까지 기다린다.
사용:  python engine/heavy.py <명령 ...>
  예)  python engine/heavy.py python engine/render.py my_reels/수요공급
자리 수: 환경변수 HEAVY_SLOTS (기본 2)
"""
import os
import subprocess
import sys
import time
from pathlib import Path

SLOTS = int(os.environ.get("HEAVY_SLOTS", "2"))
LOCKS = Path(__file__).resolve().parent / "_locks"


def alive(pid):
    if sys.platform == "win32":
        try:
            out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
            return str(pid) in out
        except Exception:
            return True
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except Exception:
        return True


def acquire():
    LOCKS.mkdir(exist_ok=True)
    waited = 0
    while True:
        for i in range(SLOTS):
            f = LOCKS / f"slot{i}.lock"
            try:
                fd = os.open(f, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, f"{os.getpid()} {' '.join(sys.argv[1:])[:200]}".encode("utf-8"))
                os.close(fd)
                return f
            except FileExistsError:
                try:
                    pid = int(f.read_text(encoding="utf-8").split()[0])
                    if not alive(pid):
                        f.unlink(missing_ok=True)  # 죽은 작업이 남긴 자리
                except Exception:
                    pass
        if waited % 60 == 0:
            print(f"[heavy] 앞 작업이 끝나길 기다리는 중... ({waited}초)", flush=True)
        time.sleep(5)
        waited += 5


def main():
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    lock = acquire()
    print(f"[heavy] 시작: {' '.join(sys.argv[1:])}", flush=True)
    try:
        rc = subprocess.run(sys.argv[1:], cwd=os.getcwd()).returncode
    finally:
        lock.unlink(missing_ok=True)
    sys.exit(rc)


if __name__ == "__main__":
    main()
