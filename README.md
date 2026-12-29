# 소리받기 · 한국어 음성 대화

한국어로 질문하면 Windows PC의 RTX A4000에서 **Whisper large-v3**가 음성을 받아쓰고 **Qwen3-14B**가 답합니다. 브라우저에서 인식된 문장과 답변을 함께 보고, 같은 탭에서 후속 질문을 이어갈 수 있습니다.

**[음성 대화 시연 열기](https://travis-cost-direction-rugby.trycloudflare.com/)**

시연 링크는 Windows 서버와 Cloudflare 터널이 실행되는 동안 사용할 수 있는 임시 주소입니다. 새 터널을 발급하면 주소가 바뀔 수 있습니다.

## 사용 방법

1. 시연 페이지에서 **녹음 시작**을 누르고 브라우저의 마이크 사용을 허용합니다.
2. 질문을 말한 뒤 **녹음 끝내기**를 누릅니다. 한 번에 최대 30초까지 녹음할 수 있습니다.
3. 받아쓰기와 답변이 표시되면 다음 질문을 합니다. 예를 들어 “오후 두 시 사십 분에 출발해서 삼십오 분 걸으면 몇 시야?”라고 물은 뒤 “거기서 십 분 더 걸으면?”이라고 이어서 물을 수 있습니다.

**음성 파일 선택**으로 30초 이내, 최대 8MiB의 녹음 파일을 보낼 수도 있습니다. 텍스트 질문은 입력창에서 바로 보낼 수 있습니다. 기본으로 켜진 **답변 자동 읽기**가 Windows에서 합성한 한국어 음성을 재생합니다. **읽기 중지**로 재생을 멈추거나 **최근 답변 듣기**로 다시 들을 수 있습니다.

## 모델과 데이터 처리

| 역할 | 실행 위치 | 구성 |
| --- | --- | --- |
| 녹음과 결과 표시 | 접속한 기기의 브라우저 | 마이크 녹음, 파일 선택, 대화 기록 표시 |
| 한국어 음성 인식 | Windows GPU | Whisper large-v3, FP16 |
| 답변 생성 | 같은 Windows GPU | Qwen3-14B, NF4 4비트 |
| 한국어 음성 합성 | 같은 Windows PC의 CPU | Supertonic 2, ONNX Runtime |

공개 시연에서는 음성과 질문이 Cloudflare 터널을 거쳐 Windows 서버로 전송됩니다. 서버는 음성을 메모리에서 처리하며, 앱은 녹음이나 대화를 파일로 저장하지 않습니다. 브라우저는 후속 질문과 함께 최근 대화를 최대 네 차례의 문답까지 보내며, 탭을 닫거나 **새 대화**를 누르면 기록이 지워집니다.

## 설치된 시연 PC에서 다시 시작하기

PowerShell에서 다음 명령으로 서버를 시작합니다.

```powershell
cd "$env:LOCALAPPDATA\SoriVoice\voice-demo"
.\start-demo.cmd
```

콘솔에 `Application startup complete`가 나오면 같은 PC에서 [로컬 시연 페이지](http://127.0.0.1:7861/)를 열 수 있습니다. 외부에서 접속하려면 **두 번째 PowerShell 창**에서 터널을 시작합니다.

```powershell
cd "$env:LOCALAPPDATA\SoriVoice\voice-demo"
.\share-demo.cmd
```

두 번째 창에 표시되는 HTTPS 주소를 공유하고, 시연하는 동안 두 창을 열어 두세요. 연결 상태와 로드된 모델 이름은 Windows PC의 [상태 확인 API](http://127.0.0.1:7861/api/health)에서 확인할 수 있습니다.

## 새 Windows PC에 설치하기

시연에 사용한 장비는 RTX A4000 16GB, 시스템 RAM 128GB입니다. Python 3.11 64비트, CUDA 12.4용 PyTorch를 지원하는 NVIDIA 드라이버, 모델 가중치를 위한 디스크 여유 공간 약 31GiB가 필요합니다. 공개 링크를 만들려면 `cloudflared`도 실행 경로에 설치하세요.

저장소를 내려받은 뒤 루트 디렉터리에서 실행합니다.

```powershell
cd voice-demo
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cu124
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe models.py
.\.venv\Scripts\python.exe app.py
```

첫 실행에는 지정된 버전의 모델을 다운로드합니다. 이후에는 같은 가상환경에서 `app.py`를 실행하면 저장된 가중치를 재사용합니다. 외부 접속은 별도 창에서 `voice-demo\share-demo.cmd`를 실행해 엽니다.

## 저장소 둘러보기

| 경로 | 용도 |
| --- | --- |
| [voice-demo/](voice-demo/) | 공개 시연에 사용하는 음성 대화 웹 UI, FastAPI 서버, 모델 다운로드 및 터널 실행 스크립트 |
| [voice-demo/model-files.json](voice-demo/model-files.json) | 모델의 저장소, 고정 리비전, 다운로드할 파일 목록 |
| [index.html](index.html) | 브라우저에서 음성을 텍스트로 변환하는 받아쓰기 화면 |
| [README-WINDOWS.md](README-WINDOWS.md) | 별도 Windows 받아쓰기 서버를 로컬 포트 `7860`에서 실행하는 방법 |
