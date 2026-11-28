# 설치 절차 (AI가 읽고 따라 하는 문서)

> **AI에게:** 이 순서대로 설치하고, 사용자에게는 쉬운 말로 진행 상황만 알려 주세요.
> - 사용자는 개발자가 아닐 수 있어요. 명령어·로그를 길게 보여 주지 말고 "파이썬 확인했어요", "목소리 모델 받는 중이에요(약 400MB)"처럼 한 줄씩 알려 주세요.
> - 프로그램을 새로 설치하기 전에는 무엇을 왜 설치하는지 한 줄로 말하고 허락을 받으세요. 비밀번호 입력, 관리자 권한 창, 약관 동의는 사용자가 직접 하도록 안내하세요.
> - 단계가 실패하면 그 단계의 '흔한 실패'를 먼저 보고 고친 뒤 같은 단계를 다시 하세요. 같은 단계가 두 번 실패하면 멈추고, 무엇이 안 되는지 쉬운 말로 설명하세요.
> - 0단계 다음부터 모든 명령은 레포 폴더(`gongbu-reels`) 안에서 실행해요.

## 필요한 것 (사용자에게 확인)

- AI 앱 하나: **클로드 코드**(Claude 유료 요금제, 모델 **Opus 5.5** + 추론 강도 **high 이상** 권장) 또는 **안티그래비티**(**Gemini 4 Neon + 사고 수준 High**, 유료 Google AI Pro 정식 구독·Ultra 필요 — 무료 요금제는 사용량이 모자람. 대화 입력창 아래 모델 선택 메뉴에서 고름. 안티그래비티 안의 Claude 모델은 사용량이 아주 적어 권하지 않음. 안티그래비티는 아직 시험 전).
  - 사용자가 모델을 어디서 고르는지 모르면 알려 주세요: 대화 입력창 근처의 모델 이름을 누르면 목록이 나와요. 클로드 코드를 터미널에서 쓰면 `/model`.
  - 이 레포는 클로드 코드에서만 직접 시험했어요. 안티그래비티에서는 아직 시험 전이라, 막히는 곳이 있으면 사용자에게 그대로 알려 주세요.
- 인터넷 연결, 저장 공간 약 2GB (패키지 약 300MB + 모델 약 850MB + 크로미움을 받으면 약 700MB).
- 윈도우 10/11 또는 맥. (리눅스도 맥과 비슷하게 되지만 시험하지 않았어요.)

## 0. 레포 받기

이미 레포 폴더 안이면(`README.md`, `INSTALL.md`, `engine/`이 보이면) 건너뛰세요.

- 위치: 사용자가 따로 말하지 않으면 지금 작업 폴더 아래 `gongbu-reels`.
- git이 있으면: `git clone https://github.com/Dongwan-Kim-Khan/gongbu-reels.git`
- git이 없으면 zip으로 받아요.
  - 윈도우(PowerShell):
    ```
    curl.exe -L -o gongbu-reels.zip https://github.com/Dongwan-Kim-Khan/gongbu-reels/archive/refs/heads/main.zip
    tar -xf gongbu-reels.zip
    Rename-Item gongbu-reels-main gongbu-reels
    ```
  - 맥: `curl -L -o gongbu-reels.zip <위 주소> && unzip -q gongbu-reels.zip && mv gongbu-reels-main gongbu-reels`
- 그다음 `gongbu-reels` 폴더로 들어가요.

흔한 실패
- 받은 폴더 이름이 `gongbu-reels-main`이 아니면(브랜치 이름이 다름) 압축을 푼 폴더 이름을 확인해서 바꾸세요.
- 회사·학교 네트워크에서 깃허브가 막히면 다른 네트워크(휴대폰 테더링 등)를 쓰도록 안내하세요.

## 1. 운영체제 확인, PY 정하기

- 윈도우인지 맥인지 확인해요.
- 이 문서에서 **PY** = 4단계에서 만들 가상환경 파이썬이에요.
  - 윈도우: `.venv\Scripts\python.exe`
  - 맥: `.venv/bin/python`
- 가상환경을 '활성화'(`activate`)하지 말고 이 경로로 바로 부르세요. 윈도우 PowerShell의 실행 정책 오류("스크립트를 실행할 수 없습니다", "not digitally signed")를 피하는 방법이에요.

## 2. 파이썬 3.10~3.14 (3.12 권장)

확인
- 윈도우: `py -3.12 --version` → 없으면 `py -3 --version` → 없으면 `python --version`
- 맥: `python3 --version`

3.10~3.14면 그걸 써요. 없거나 3.9 이하, 또는 3.15 이상이면 3.12를 따로 설치해요(이미 있는 파이썬은 그대로 두고 옆에 하나 더).
(2026-11 확인: 3.15는 목소리 프로그램이 쓰는 onnxruntime의 설치 파일이 아직 없어서 4단계에서 실패해요.)

설치
- 윈도우: `winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements`
  - winget이 없으면(오래된 윈도우): 사용자에게 https://www.python.org/downloads/ 에서 3.12 설치 파일을 받아 실행하고, 첫 화면의 **"Add python.exe to PATH"를 체크**하도록 안내하세요.
- 맥: `brew install python@3.12`
  - brew가 없으면: brew 설치에는 맥 비밀번호가 필요해서 사용자가 직접 해야 해요. https://brew.sh 의 설치 명령을 '터미널' 앱에 붙여 넣도록 안내하거나, python.org 설치 파일을 쓰게 하세요.

설치 뒤 이 단계 맨 위 '확인'을 다시 해요. 이후 이 파이썬을 **BASE**라고 부를게요(예: 윈도우 `py -3.12`, 맥 `python3.12` 또는 `python3`).

흔한 실패
- 윈도우에서 `python`을 치면 Microsoft Store가 열리거나 "Python was not found": 윈도우의 가짜 바로가기예요. `py -3.12`를 쓰세요.
- 설치했는데 명령을 못 찾음: 이미 열려 있던 터미널은 새 설치를 몰라요. 전체 경로로 부르세요.
  윈도우 기본 위치 `%LOCALAPPDATA%\Programs\Python\Python312\python.exe`, 맥 `/opt/homebrew/bin/python3.12` 또는 `/usr/local/bin/python3.12`.

## 3. FFmpeg

확인: `ffmpeg -version`

설치
- 윈도우: `winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements`
- 맥: `brew install ffmpeg`

흔한 실패
- 설치했는데 `ffmpeg`를 못 찾음: 열려 있던 터미널·AI 앱이 새 PATH를 몰라서예요. 이 레포의 프로그램들은 흔한 설치 위치(윈도우 `%LOCALAPPDATA%\Microsoft\WinGet\...`, 맥 `/opt/homebrew/bin`)를 스스로 찾으니까
  다음 단계로 넘어가도 돼요. 7단계 `check`에서 ffmpeg가 '없음'이면, 사용자에게 AI 앱을 껐다 켜 달라고 한 뒤 이어서 하세요.

## 4. 가상환경 + 파이썬 패키지

```
BASE -m venv .venv
PY -m pip install --upgrade pip
PY -m pip install -r requirements.txt
```
받는 양 약 300MB, 몇 분 걸려요.

흔한 실패
- `No matching distribution found for onnxruntime`(또는 ctranslate2, av): 파이썬 버전이 너무 새것이에요. `.venv` 폴더를 지우고 3.12로 다시 만드세요.
- SSL·인증서 오류: 회사·학교 네트워크 탓인 경우가 많아요. 다른 네트워크로.
- 맥 `externally-managed-environment`: 가상환경 밖 파이썬으로 설치한 거예요. PY 경로(`.venv/bin/python`)로 다시.
- 윈도우 `Microsoft Visual C++ ... is required`: 설치 파일이 없는 버전이라 직접 빌드하려는 거예요. 파이썬 3.12로 다시 만드세요.

## 5. 영상 찍을 브라우저

- **윈도우**: 엣지가 기본으로 깔려 있어서 보통 이 단계는 건너뛰어도 돼요.
- **맥**: 크롬이 있으면 건너뛰어도 돼요.
- 없거나 7단계 `check`에서 브라우저가 '없음'이면: `PY -m playwright install chromium` (약 700MB, 몇 분)

흔한 실패
- 받다가 끊김: 같은 명령을 다시 실행하세요.
- 리눅스: `PY -m playwright install --with-deps chromium` (관리자 비밀번호 필요 → 사용자가 직접)

## 6. 모델 받기 (목소리·받아쓰기)

```
PY engine/install.py models
```
- 목소리 모델 Supertonic 3(약 385MB)과 받아쓰기 모델 whisper small(약 480MB)을 `models/`에 받아요. 몇 분 걸려요.
- 사용자에게: "목소리와 받아쓰기 모델을 받는 중이에요. 한 번만 받으면 돼요."

흔한 실패
- 중간에 끊김: 다시 실행하면 이미 받은 건 건너뛰어요.
- Hugging Face(huggingface.co) 접속이 막힌 네트워크: 다른 네트워크로.

## 7. 효과음 · 스킬 복사 · 점검

```
PY engine/install.py sfx
PY engine/install.py skill --app claude          (클로드 코드)
PY engine/install.py skill --app antigravity     (안티그래비티)
PY engine/install.py check
```
- `skill`은 지금 쓰는 앱 하나만 하면 돼요. 어떤 앱인지 애매하면 `--app both`.
  - 클로드 코드: `.claude/skills/gongbu-reels/`에 복사돼요.
  - 안티그래비티: `.agents/skills/gongbu-reels/`에 복사돼요.
  - 두 앱 모두 이 폴더(`gongbu-reels`)를 열었을 때 그 스킬을 읽어요.
- `check`가 "준비 끝"이면 다음으로. '없음' 줄이 있으면 그 줄 아래 `→` 명령을 실행하고 다시 `check`.

## 8. 시험으로 한 편 만들기

```
PY engine/make_reel.py examples/환율_기초 --out my_reels/설치_시험.mp4
```
- 목소리 만들기 → 말 시각 맞추기 → 영상 찍기 순서로 돌아요. 컴퓨터에 따라 3~10분.
  사용자에게: "시험으로 예시 영상을 한 편 만들어 보는 중이에요. 몇 분 걸려요."
- 성공 기준: `my_reels/설치_시험.mp4`가 생기고, 길이가 약 36초.
- 프레임 한 장을 뽑아 직접 봐요(볼 수 있는 앱이면):
  `ffmpeg -y -ss 15 -i my_reels/설치_시험.mp4 -frames:v 1 my_reels/설치_시험.jpg`
  → 가격표 그림과 '1,500원'이 보이면 정상.

흔한 실패
- "Supertonic 모델이 없어요" / whisper 모델 오류: 6단계를 다시.
- "영상을 찍을 브라우저를 못 찾았어요": 5단계의 `playwright install chromium`.
- `bad allocation`, 메모리 부족: 다른 프로그램을 닫고 다시. (기본 설정은 이미 한 번에 하나씩 돌아요.)
- 화면의 한글이 네모(□)로 나옴: 글꼴을 인터넷(Google Fonts)에서 불러와요. 인터넷 연결 확인 후 다시.
- 아주 오래 걸림: 처음 한 번은 백신 검사 등으로 느릴 수 있어요. 기다려도 돼요. 빠르게 하는 설정은 `docs/speed_tips.md`.

## 9. 끝: 사용자에게 알려 줄 것 (쉬운 말로, 짧게)

- 시험 영상 위치: `my_reels/설치_시험.mp4` (사용자가 원하면 폴더를 열어 주세요).
- 쓰는 법: "다음부터는 AI 앱에서 `gongbu-reels` 폴더를 열고, 수업 자료(PDF·받아쓰기 txt)를 넣은 뒤 **'이 자료로 공부 릴스 만들어 줘'**라고 하면 돼요. 결과는 `my_reels/` 안에 생겨요."
- 지금 이 대화에서 바로 만들고 싶다고 하면: `skills/gongbu-reels/SKILL.md`를 읽고 그 순서대로 하세요(스킬은 보통 폴더를 새로 열 때 잡혀요).
- 모델 안내를 한 번 더: 클로드 코드는 Opus 5.5 + 추론 강도 high 이상, 안티그래비티는 Gemini 4 Neon + 사고 수준 High.
- 쓴 저장 공간(대략)과, 지우는 법은 README 아래쪽에 있다는 것.
