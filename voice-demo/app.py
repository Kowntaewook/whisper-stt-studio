"""Windows GPU voice conversation demo. Run this file from its own directory."""
import asyncio
import io
import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.environ.setdefault("HF_HOME", str(ROOT / "models"))
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
import av
import numpy as np
import torch
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from starlette.concurrency import run_in_threadpool
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, WhisperForConditionalGeneration, WhisperProcessor
from models import MODELS, model_dir
from speech import KoreanSpeech

STT = MODELS["stt"]["repo"]
CHAT = MODELS["chat"]["repo"]
CHAT_CONTEXT = 4096
REPLY_TOKENS = 192
RATE = 16000
MAX_SECONDS = 30
lock = asyncio.Lock()
speech_lock = asyncio.Lock()

@asynccontextmanager
async def lifespan(app):
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable. Check the GPU driver and the CUDA build of PyTorch.")
    print("GPU:", torch.cuda.get_device_name(0), flush=True)
    stt_dir = model_dir("stt")
    chat_dir = model_dir("chat")
    quantization = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.float16,
    )
    app.state.tokenizer = AutoTokenizer.from_pretrained(chat_dir, local_files_only=True)
    app.state.chat = AutoModelForCausalLM.from_pretrained(
        chat_dir, dtype=torch.float16, quantization_config=quantization,
        device_map={"": 0}, use_safetensors=True, local_files_only=True,
    ).eval()
    app.state.proc = WhisperProcessor.from_pretrained(stt_dir)
    app.state.stt = WhisperForConditionalGeneration.from_pretrained(
        stt_dir, dtype=torch.float16, device_map={"": 0}, use_safetensors=True, local_files_only=True,
    ).eval()
    print("Both models loaded on CUDA.", flush=True)
    app.state.speech = KoreanSpeech()
    yield

app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

@app.get("/")
def home():
    return FileResponse(ROOT / "voice.html", headers={"Cache-Control": "no-store"})

@app.get("/api/health")
def health():
    gib = 1024**3
    return {
        "ready": True, "device": torch.cuda.get_device_name(0), "stt": STT, "chat": CHAT,
        "stt_precision": "FP16", "chat_precision": "NF4",
        "tts": MODELS["tts"]["repo"], "tts_device": "cpu",
        "cuda_allocated_gib": round(torch.cuda.memory_allocated() / gib, 2),
        "cuda_peak_allocated_gib": round(torch.cuda.max_memory_allocated() / gib, 2),
        "gpu_total_gib": round(torch.cuda.get_device_properties(0).total_memory / gib, 2),
    }

async def limited_body(request, limit):
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > limit:
            raise HTTPException(413, "파일이 너무 큽니다.")
        data.extend(chunk)
    return bytes(data)

def decode(data):
    frames = []
    count = 0
    try:
        with av.open(io.BytesIO(data), options={"protocol_whitelist":"pipe","format_whitelist":"wav,mp3,ogg,flac,matroska,webm,mov,mp4,m4a,3gp,3g2,mj2,aac"}, format=None) as audio:
            if audio.format.name not in {"wav","mp3","ogg","flac","matroska,webm","mov,mp4,m4a,3gp,3g2,mj2","aac"}:
                raise HTTPException(415, "지원하지 않는 오디오 형식입니다.")
            stream = audio.streams.audio[0]
            resampler = av.AudioResampler(format="fltp", layout="mono", rate=RATE)
            for frame in audio.decode(stream):
                for part in resampler.resample(frame):
                    count += part.samples
                    if count > (MAX_SECONDS + 1) * RATE:
                        raise HTTPException(422, "30초 이하로 녹음해 주세요.")
                    frames.append(part.to_ndarray().ravel())
            frames.extend(f.to_ndarray().ravel() for f in resampler.resample(None))
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "오디오를 읽을 수 없습니다.")
    wave = np.concatenate(frames)[:MAX_SECONDS * RATE] if frames else np.array([])
    if len(wave) < RATE // 5 or np.max(np.abs(wave)) < 0.002:
        raise HTTPException(422, "음성이 들리지 않습니다. 다시 녹음해 주세요.")
    return wave

@torch.inference_mode()
def hear(data):
    wave = decode(data)
    features = app.state.proc(wave, sampling_rate=RATE, return_tensors="pt").input_features.to("cuda", torch.float16)
    ids = app.state.stt.generate(features, language="ko", task="transcribe", max_new_tokens=180)
    text = app.state.proc.batch_decode(ids, skip_special_tokens=True)[0].strip()
    if not text:
        raise HTTPException(422, "음성을 인식하지 못했습니다.")
    return text

@torch.inference_mode()
def answer(messages):
    tok = app.state.tokenizer
    system = {"role":"system","content":"한국어 음성 대화 도우미입니다. 질문에 정확하게 답하고 보통 한두 문장으로 자연스럽게 말하세요."}
    while True:
        inputs = tok.apply_chat_template(
            [system, *messages], add_generation_prompt=True, enable_thinking=False,
            tokenize=True, return_tensors="pt", return_dict=True,
        )
        if inputs.input_ids.size(1) + REPLY_TOKENS <= CHAT_CONTEXT:
            break
        if len(messages) == 1:
            raise HTTPException(422, "질문을 조금 줄여서 다시 보내 주세요.")
        messages = messages[2:]
    inputs = inputs.to("cuda")
    result = app.state.chat.generate(**inputs, max_new_tokens=REPLY_TOKENS, do_sample=False)
    return tok.decode(result[0, inputs.input_ids.size(1):], skip_special_tokens=True).strip()

@app.post("/api/listen")
async def listen(request: Request):
    if lock.locked():
        raise HTTPException(429, "다른 요청을 처리 중입니다. 잠시 후 다시 시도하세요.")
    async with lock:
        data = await asyncio.wait_for(limited_body(request, 8*1024*1024), timeout=45)
        return {"text": await run_in_threadpool(hear, data)}

@app.post("/api/chat")
async def chat(request: Request):
    try:
        messages = json.loads(await asyncio.wait_for(limited_body(request, 32000), timeout=10))
        if not isinstance(messages,list) or not (1 <= len(messages) <= 9 and len(messages)%2):
            raise ValueError()
        for i, m in enumerate(messages):
            if set(m) != {"role","content"} or m["role"] != ("assistant" if i%2 else "user") or not isinstance(m["content"], str) or not 0 < len(m["content"].strip()) <= 2000:
                raise ValueError()
    except (ValueError, TypeError, KeyError):
        raise HTTPException(422, "대화 내용을 확인해 주세요.")
    if lock.locked():
        raise HTTPException(429, "GPU가 사용 중입니다. 잠시 후 다시 시도하세요.")
    async with lock:
        return {"text": await run_in_threadpool(answer, messages)}


@app.post("/api/speak")
async def speak(request: Request):
    try:
        data = json.loads(await asyncio.wait_for(limited_body(request, 16000), timeout=10))
    except (ValueError, TimeoutError):
        raise HTTPException(422, "읽을 문장을 확인해 주세요.")
    text = data.get("text") if isinstance(data, dict) else None
    if not isinstance(text, str) or not 0 < len(text.strip()) <= 2000:
        raise HTTPException(422, "읽을 문장은 2,000자 이내로 입력해 주세요.")
    if speech_lock.locked():
        raise HTTPException(429, "다른 답변을 읽는 중입니다. 잠시 후 다시 들어 주세요.")
    async with speech_lock:
        audio = await run_in_threadpool(app.state.speech.wav, text.strip())
    return Response(audio, media_type="audio/wav", headers={"Cache-Control": "no-store"})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=7861, limit_concurrency=12, access_log=False)
