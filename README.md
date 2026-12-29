# 소리받기 · 한국어 음성 대화

한국어로 질문하면 답을 목소리로 들려주는 웹 앱입니다. Windows PC의 RTX A4000에서 **Whisper large-v3**가 질문을 받아쓰고 **Qwen3-14B**가 답을 만듭니다. 같은 PC에서 **Supertonic 2**가 답변을 한국어 음성으로 합성하면 브라우저가 자동으로 재생합니다.

**[음성 대화 시연 열기](https://travis-cost-direction-rugby.trycloudflare.com/)**

시연 링크는 Windows 서버와 Cloudflare 터널이 실행되는 동안 사용할 수 있는 임시 주소입니다. 새 터널을 발급하면 주소가 바뀔 수 있습니다.

## 사용 방법

1. 시연 페이지에서 **녹음 시작**을 누르고 브라우저의 마이크 사용을 허용합니다.
2. 질문을 말한 뒤 **녹음 끝내기**를 누릅니다. 한 번에 최대 30초까지 녹음할 수 있습니다.
3. 화면에서 받아쓴 질문을 확인하고 음성 답변을 듣습니다. 이어서 물으려면 **녹음 시작**을 다시 누릅니다. 답변 재생 중에 녹음을 시작하면 재생이 멈춥니다.

**음성 파일 선택**으로 30초 이내, 최대 8MiB의 녹음 파일을 보낼 수 있습니다. 텍스트로 입력한 질문에도 음성으로 답합니다. **답변 자동 읽기**를 끄면 글로만 볼 수 있고, **최근 답변 듣기**를 누르면 마지막 답변을 들을 수 있습니다. 브라우저가 자동 재생을 보류한 경우에도 이 버튼을 사용하세요.

### 시연에서 확인한 대화

| 단계 | 실제 결과 |
| --- | --- |
| 한국어 질문 녹음을 Whisper로 받아쓰기 | “안녕하세요 서울은 어느 나라의 수도인가요” |
| Qwen의 답변을 Supertonic으로 읽기 | “안녕하세요! 서울은 대한민국의 수도입니다.” (3.9초 분량의 WAV) |
| 생성한 WAV를 Whisper로 다시 받아쓰기 | “안녕하세요. 서울은 대한민국의 수도입니다.” |

공개 웹페이지에서도 인사를 요청해 답변이 자동으로 재생되고, 재생이 끝나면 **최근 답변 듣기** 버튼이 표시되는 것을 확인했습니다.

## 모델과 데이터 처리

| 역할 | 실행 위치 | 구성 |
| --- | --- | --- |
| 녹음과 결과 표시 | 접속한 기기의 브라우저 | 마이크 녹음, 파일 선택, 대화 기록 표시 |
| 한국어 음성 인식 | Windows GPU | Whisper large-v3, FP16 |
| 답변 생성 | 같은 Windows GPU | Qwen3-14B, NF4 4비트 |
| 한국어 음성 합성 | 같은 Windows PC의 CPU | Supertonic 2, ONNX Runtime |

공개 시연에서는 음성과 질문이 Cloudflare 터널을 거쳐 Windows 서버로 전송됩니다. 서버는 음성을 메모리에서 처리하며, 앱은 녹음이나 대화를 파일로 저장하지 않습니다. 브라우저는 후속 질문과 함께 최근 대화를 최대 네 차례의 문답까지 보내며, 탭을 닫거나 **새 대화**를 누르면 기록이 지워집니다.

### 음성 대화 API

| 요청 | 입력 | 응답 |
| --- | --- | --- |
| `POST /api/listen` | 오디오 파일의 바이너리 본문 | 받아쓴 문장이 담긴 `{"text": "..."}` |
| `POST /api/chat` | 대화 순서대로 배열에 담은 `role`, `content` 메시지 | 답변이 담긴 `{"text": "..."}` |
| `POST /api/speak` | 읽을 문장이 담긴 JSON `{"text": "안녕하세요!"}` (최대 2,000자) | 바로 재생할 수 있는 `audio/wav` |
| `GET /api/health` | 없음 | 준비 상태, GPU, 음성 인식·대화·음성 합성 모델 이름 |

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
