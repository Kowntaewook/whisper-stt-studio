# 소리받기 음성 대화 시연

Windows의 NVIDIA GPU에서 Whisper large-v3 (FP16)이 최대 30초의 한국어 음성을 받아쓰고 Qwen3-14B (NF4 4비트)이 대화 기록을 참고해 답합니다. Supertonic 2가 같은 Windows PC의 CPU에서 한국어 답변을 합성합니다. 브라우저는 답변을 자동으로 재생합니다. **답변 자동 읽기**를 끄거나 **최근 답변 듣기**로 다시 들을 수 있습니다.

## Windows에서 시작하기

이미 설치한 PC에서는 `%LOCALAPPDATA%\SoriVoice\voice-demo`에서 `start-demo.cmd`를 실행합니다. 콘솔에 `Application startup complete`가 보이면 로컬 주소 http://127.0.0.1:7861 에서 대화할 수 있습니다. 별도 창에서 `share-demo.cmd`를 실행하고 표시된 HTTPS 주소를 여세요. 시연 중에는 두 창과 PC를 켜 두세요.

이 PC에서는 기존 터널 연결 정보를 사용합니다. 새 PC에서는 실행할 때마다 임시 주소를 발급받습니다. 기존 임시 주소가 만료되면 새 터널 발급이 필요합니다. Windows의 `%LOCALAPPDATA%\SoriVoice\tunnel`에는 연결용 자격 증명이 있으므로 이 폴더는 비공개로 보관하세요.

새 PC에서는 CUDA를 지원하는 NVIDIA 드라이버, Python 3.11 x64 및 cloudflared가 필요합니다. 다음 명령은 Python 환경에 GPU 런타임과 웹 서버 패키지를 설치합니다. 이 환경의 python과 cloudflared를 PATH에서 실행할 수 있게 한 뒤 위 두 스크립트를 실행하세요.

```powershell
python -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cu124
python -m pip install -r requirements.txt
```

첫 설치 때는 새 가중치를 위해 디스크 여유 공간 약 31GiB가 필요합니다. 대화 모델은 로딩할 때 4비트로 변환하고, 입력과 답변을 합쳐 최대 4,096토큰을 사용합니다. 첫 실행 시 models.py가 [Whisper](https://huggingface.co/openai/whisper-large-v3), [Qwen](https://huggingface.co/Qwen/Qwen3-14B), [Supertonic 2](https://huggingface.co/Supertone/supertonic-2)의 지정된 리비전을 models 폴더에 받습니다. 이후에는 로컬 가중치를 사용합니다. 음성은 메모리에서 처리하며 대화 기록은 각 탭에서 관리합니다. 시연 링크에 접속한 사람이 질문을 보낼 수 있습니다. [Cloudflare Quick Tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)
