# Windows A4000 local STT server

This mode runs Whisper on the Windows PC instead of in the browser. The server listens only on `127.0.0.1:7860`, so it is not exposed to the public internet or the local network.

## Requirements

- Windows 10 or 11, 64-bit
- NVIDIA driver for the RTX A4000
- Python 3.11, 64-bit
- CUDA 12.x runtime libraries required by the installed CTranslate2 wheel

## Start

1. Double-click `start-windows.bat`.
2. On first launch, the script creates `.venv`, installs the Python packages, and downloads Whisper Large v3 into `models/`.
3. Open `http://127.0.0.1:7860` in Chrome on the same Windows PC.

Later launches reuse the local Python environment and model cache. Audio is sent only to the loopback server on this PC, and transcription runs on the NVIDIA GPU in FP16.

The public Netlify page remains a browser-local version. The Windows GPU server is available at the localhost URL while `start-windows.bat` is running.

## GPU requirements

The Windows CTranslate2 wheels support GPU execution with CUDA 12.x. CTranslate2 4.6.3 and newer no longer require cuDNN for speech recognition. See the [CTranslate2 installation guide](https://opennmt.net/CTranslate2/installation.html) and the [faster-whisper requirements](https://github.com/SYSTRAN/faster-whisper#requirements).
