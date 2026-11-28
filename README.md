<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="공부 릴스 자동 제작 — 수업 자료를 넣으면 1분짜리 세로 공부 릴스가 나와요. PDF, 대본, 화면, 목소리, 자막, mp4 순서로 만들어져요.">
</p>

<p align="center">
  수업 자료를 AI 앱에 넣고 <b>"이 자료로 공부 릴스 만들어 줘"</b> 한마디면,<br>
  대본 · 모션그래픽 · 목소리 · 말에 맞춘 자막까지 들어간 <b>1080×1920 mp4</b>가 나와요.
</p>

## 이런 게 나와요

<p align="center">
  <img src="./assets/readme/showcase.png" width="100%" alt="예시 영상 '환율 기초'의 다섯 장면: 0초 훅, 가격표가 1,300원에서 1,500원으로 바뀜, 같은 돈 비교, 원화 가치 하락 결론, 수출 배 생활 예시">
</p>

<p align="center">
  <img src="./assets/readme/demo.gif" width="270" alt="예시 영상 앞부분 14초가 실제로 재생되는 모습"><br>
  <b>예시: 환율 기초 (36초)</b> · 직접 쓴 노트 한 장(<a href="examples/환율_기초/note.md"><code>note.md</code></a>)으로 만든 영상<br>
  장면마다 스타일이 다르고, 글자는 목소리가 그 단어를 말하는 순간에 떠요 · <a href="examples/환율_기초/result.mp4">전체 영상 보기</a>
</p>

## 어떻게 만들어지나

<p align="center">
  <img src="./assets/readme/workflow.svg" width="100%" alt="AI가 자료를 읽고 대본과 화면 코드를 쓰고, 내 컴퓨터에서 무료 프로그램이 목소리(Supertonic), 자막 시각(faster-whisper), 화면 찍기와 합치기(Playwright, FFmpeg)를 해서 mp4가 나와요">
</p>

- **AI는 글만 써요.** 자료를 읽고 개념 하나를 골라 대본(`script.json`)과 화면 코드(`index.html`)를 써요.
- **나머지는 내 컴퓨터에서, 무료로.** 목소리를 만들고, 단어마다 실제로 말한 시각을 찾고, 화면을 1/30초마다 찍어 mp4로 합쳐요. 인터넷 서비스에 돈을 더 내지 않아요.

## 필요한 것

AI 앱 **하나**면 돼요. 클로드 코드 **또는** 안티그래비티.

**클로드 코드 (Claude Code)**
- 요금: Claude 유료 요금제(Pro 이상)
- 모델: **Opus 5.5**, 추론 강도(effort) **high 이상**
- 고르는 곳: 대화 입력창 근처의 모델 이름을 누르면 목록이 나와요. 같은 메뉴에서 추론 강도도 올려요. 터미널에서는 `/model`.

**안티그래비티 (Antigravity)**
- 요금: 유료 Google AI Pro(정식 구독) 또는 Ultra. 무료 요금제로는 사용량이 모자라 한 편을 끝까지 만들기 어려워요.
- 모델: **Gemini 4 Neon**, 사고 수준 **High**. 안티그래비티 안의 Claude 모델은 사용량이 아주 적어서 권하지 않아요.
- 고르는 곳: 대화 입력창 아래의 모델 선택 메뉴.

그 밖의 프로그램(파이썬, FFmpeg 등)은 설치할 때 AI가 확인하고 없으면 깔아요. 인터넷과 저장 공간 약 2GB가 필요해요.

## 설치 (3단계)

<p align="center">
  <img src="./assets/readme/steps.svg" width="100%" alt="설치 3단계: 1 AI 앱 열고 모델 고르기, 2 이 레포 주소 붙여 넣기, 3 설치해 줘라고 말하기">
</p>

1. **AI 앱을 열어요.** 새 대화를 열고, 위에 적은 모델을 먼저 골라요.
2. **이 레포 주소를 붙여 넣어요.**
   ```
   https://github.com/Dongwan-Kim-Khan/gongbu-reels
   ```
3. **"설치해 줘"라고 말해요.**

AI가 [`INSTALL.md`](INSTALL.md)를 읽고 순서대로 설치해요. 인터넷 속도에 따라 10~30분쯤 걸려요.
중간에 "이 명령을 실행해도 될까요?"처럼 허락을 물으면 내용을 보고 허락해 주세요.
마지막에 예시 영상을 한 편 만들어 보고 결과 파일 위치를 알려 줘요.

> AI에게: 이 레포를 설치해 달라는 요청을 받았다면 `INSTALL.md`를 처음부터 끝까지 읽고 그 순서대로 진행해 주세요.

## 쓰는 법

AI 앱에서 설치된 `gongbu-reels` 폴더를 열고, 수업 자료를 넣은 뒤 이렇게 말하면 돼요.

```
이 자료로 공부 릴스 만들어 줘
```

- **넣을 수 있는 자료**: PDF(슬라이드·교재 일부), 녹음 받아쓰기 txt, 필기 메모·사진.
- **결과**: `my_reels/<날짜_주제>/result.mp4` (세로 1080×1920, 40~80초).
- **고치기**: 말로 하면 돼요. "목소리 여자로 바꿔 줘", "두 번째 장면 글자 더 크게", "더 짧게".
- **걸리는 시간**: 대본·화면은 AI가 쓰는 동안, 그다음 목소리 약 30초 + 시각 맞추기 약 1분 + 영상 찍기 몇 분.
- 목소리는 AI 목소리예요. 인스타그램에 올릴 때는 'AI 정보' 표시를 켜 주세요.
- AI가 자료에 있는 사실만 쓰게 해 두었지만, 올리기 전에 숫자·이름은 한 번 직접 확인해 주세요.

## 쓰는 프로그램

| 이름 | 하는 일 | 비용 |
|---|---|---|
| 클로드 코드 / 안티그래비티 | 자료 읽기, 대본·화면 코드 쓰기, 검수 | 유료 요금제 |
| 모션 키트 `engine/kit/kit.js` | 시간·카메라·단어 자막·효과음 자리 잡기 | 무료 (MIT) |
| [Supertonic 3](https://github.com/supertone-inc/supertonic) | 목소리 (내 컴퓨터에서) | 무료 (코드 MIT, 모델 OpenRAIL-M) |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | 단어마다 말한 시각 찾기 | 무료 (MIT) |
| [Playwright](https://playwright.dev/python/) | 화면을 1/30초마다 찍기 | 무료 (Apache-2.0) |
| [FFmpeg](https://ffmpeg.org/) | mp4로 합치기, 소리 섞기 | 무료 (LGPL/GPL) |
| 효과음 `engine/sfx/make_sfx.py` | 효과음 10종을 직접 합성 | 무료 (MIT) |
| Google Fonts | 화면 글꼴 | 무료 (OFL) |

배경음악은 기본으로 넣지 않아요. 쓸 권리가 확실한 음악이 있으면 `engine/bgm/`에 넣고 AI에게 "배경음악 넣어 줘"라고 하면 돼요.

## 알아 둘 것

- 클로드 코드(Opus 5.5 + high)로 만들고 시험했어요. **안티그래비티에서는 아직 직접 시험 전이에요.** 같은 설치 문서와 스킬을 쓰게 만들어 두었어요.
- 다른 코딩 AI 앱(예: ChatGPT 요금제의 코덱스)도 레포 맨 위 [`AGENTS.md`](AGENTS.md)를 따라 하게 해 두었지만, 시험은 안 했어요.
- 윈도우 10/11, 맥에서 쓰도록 만들었어요(시험은 윈도우 11).
- 안티그래비티 모델 이름은 2026년 11월 28일 공식 문서 기준이에요(자주 바뀌어요).

<details>
<summary><b>폴더 구조</b></summary>

```
gongbu-reels/
  README.md, INSTALL.md       사람용 안내 / AI가 따라 하는 설치 절차
  AGENTS.md                   다른 AI 앱용 안내
  skills/gongbu-reels/        AI가 릴스를 만드는 절차(스킬). 설치 때 앱이 읽는 자리로 복사돼요
  engine/                     목소리·시각 맞추기·영상 찍기 프로그램과 모션 키트
  examples/환율_기초/          예시 한 편(자료·대본·화면·결과)
  my_reels/                   내가 만든 릴스가 쌓이는 곳
  docs/speed_tips.md          빨리 뽑는 법(선택)
  assets/readme/              이 페이지 그림
```
</details>

<details>
<summary><b>지우고 싶을 때</b></summary>

AI에게 "gongbu-reels 지워 줘"라고 하거나 폴더를 통째로 지우면 돼요. 모델과 파이썬 패키지는 이 폴더 안에 있어요.
설치 때 크로미움을 받았다면 그건 컴퓨터의 공용 폴더에 있어서, 폴더를 지우기 전에 `.venv` 파이썬으로 `-m playwright uninstall --all`을 먼저 실행해요. 파이썬·FFmpeg도 따로 지워야 해요.
</details>

---

**추신: 빨리 뽑는 법(선택)** → [`docs/speed_tips.md`](docs/speed_tips.md)
여러 개를 동시에 돌리는 설정이에요. 기본은 꺼 두었어요. 돌리는 동안은 컴퓨터가 좀 바빠져요.

공부 자료(학습노트) 자동화는 다음에 따로 올릴 예정이에요.

<sub>MIT License</sub>
