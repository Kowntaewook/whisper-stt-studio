from __future__ import annotations

import os
import shutil
import tempfile
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / "models"
MODEL_DIR.mkdir(exist_ok=True)
MODEL_NAME = os.environ.get("WHISPER_MODEL", "large-v3")
MAX_UPLOAD_BYTES = 1024 * 1024 * 1024
ALLOWED_SUFFIXES = {".wav", ".mp3", ".m4a", ".aac", ".ogg", ".webm", ".flac"}
LANGUAGE_CODES = {
    "korean": "ko",
    "english": "en",
    "japanese": "ja",
    "chinese": "zh",
}

whisper_model = None
inference_lock = threading.Lock()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global whisper_model
    from faster_whisper import WhisperModel

    print(f"Loading {MODEL_NAME} on the local NVIDIA GPU...")
    print(f"Model cache: {MODEL_DIR}")
    whisper_model = WhisperModel(
        MODEL_NAME,
        device="cuda",
        compute_type="float16",
        download_root=str(MODEL_DIR),
    )
    print("Whisper is ready at http://127.0.0.1:7860")
    yield
    whisper_model = None


app = FastAPI(title="Sorigatgi Windows STT", lifespan=lifespan)


@app.get("/api/health")
def health() -> dict[str, str]:
    if whisper_model is None:
        raise HTTPException(status_code=503, detail="Whisper model is not ready.")
    return {
        "status": "ready",
        "device": "NVIDIA GPU · CUDA",
        "model": MODEL_NAME,
    }


def transcribe_file(path: str, language: str | None) -> dict[str, object]:
    if whisper_model is None:
        raise RuntimeError("Whisper model is not ready.")
    with inference_lock:
        segments, info = whisper_model.transcribe(
            path,
            language=language,
            beam_size=5,
            vad_filter=True,
        )
        completed_segments = list(segments)
    return {
        "text": "".join(segment.text for segment in completed_segments).strip(),
        "duration": info.duration,
        "language": info.language,
        "device": "Windows A4000 GPU",
    }


@app.post("/api/transcribe")
async def transcribe(
    file: UploadFile = File(...),
    language: str = Form(""),
) -> dict[str, object]:
    suffix = Path(file.filename or "audio.wav").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(status_code=415, detail="지원하는 오디오 파일을 선택해 주세요.")

    file.file.seek(0, os.SEEK_END)
    size = file.file.tell()
    file.file.seek(0)
    if size > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="오디오 파일은 1GB 이하로 선택해 주세요.")

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(prefix="sorigatgi-", suffix=suffix, delete=False) as temp_file:
            temp_path = temp_file.name
            shutil.copyfileobj(file.file, temp_file)

        language_code = LANGUAGE_CODES.get(language, language or None)
        return await run_in_threadpool(transcribe_file, temp_path, language_code)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"전사 중 오류가 발생했습니다: {exc}") from exc
    finally:
        await file.close()
        if temp_path:
            Path(temp_path).unlink(missing_ok=True)


@app.get("/")
def home() -> FileResponse:
    return FileResponse(ROOT / "index.html", media_type="text/html; charset=utf-8")


app.mount("/assets", StaticFiles(directory=ROOT / "assets"), name="assets")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=7860, log_level="info")
