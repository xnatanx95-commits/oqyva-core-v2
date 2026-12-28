import base64
import binascii
import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional
from .router import analyze_request
from .memory import MemoryStore
from .providers.openai_provider import OpenAIProvider
from .auth import router as auth_router

app = FastAPI(
    title="OQYVA CORE",
    version="0.2.0",
    description="Provider-connected intelligence engine."
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://oqyva-frontend.onrender.com"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

memory = MemoryStore()
app.include_router(auth_router)


class CoreRequest(BaseModel):
    user_id: str = Field(min_length=1, max_length=80)
    message: str = Field(min_length=1, max_length=5000)
    remember: bool = False
    language: str = Field(default="en", pattern="^(he|en|ar|es|fr|ru|de|pt|hi|zh)$")


class CoreResponse(BaseModel):
    intent: str
    confidence: float
    response: str
    plan: list[str]
    memory_used: Optional[str] = None


class AudioTranscriptionRequest(BaseModel):
    audio_base64: str = Field(min_length=1, max_length=14_000_000)
    audio_format: str = Field(pattern="^(webm|mp4|wav|ogg|mp3|m4a|aac|flac)$")
    language: str = Field(default="he", pattern="^(he|en|ar|es|fr|ru|de|pt|hi|zh)$")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "OQYVA CORE",
        "version": "0.2.0"
    }


@app.post("/v1/transcribe")
def transcribe_voice(payload: AudioTranscriptionRequest):
    try:
        audio_bytes = base64.b64decode(payload.audio_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Invalid audio data.") from exc

    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Audio is empty.")
    if len(audio_bytes) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Audio file is too large.")

    try:
        text = OpenAIProvider().transcribe(
            audio_bytes,
            payload.audio_format,
            payload.language,
        )
    except Exception as exc:
        logging.exception("OQYVA voice transcription failed")
        raise HTTPException(
            status_code=502,
            detail=f"Audio transcription failed: {str(exc)[:600]}",
        ) from exc

    if not text.strip():
        raise HTTPException(status_code=422, detail="No speech was detected.")
    return {"text": text}


@app.post("/v1/core", response_model=CoreResponse)
def run_core(payload: CoreRequest):
    saved = memory.get(payload.user_id)

    try:
        result = analyze_request(payload.message, saved, payload.language)
    except Exception as exc:
        logging.exception("OQYVA CORE provider request failed")
        # Expose only safe RuntimeError messages for configuration and empty-response diagnosis.
        safe_reason = str(exc)[:240] if isinstance(exc, RuntimeError) else type(exc).__name__
        raise HTTPException(
            status_code=502,
            detail=f"AI provider request failed: {safe_reason}"
        ) from exc

    if payload.remember:
        memory.save(payload.user_id, payload.message)

    return CoreResponse(**result, memory_used=saved)
