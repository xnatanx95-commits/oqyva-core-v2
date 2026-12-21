from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional
from .router import analyze_request
from .memory import MemoryStore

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


class CoreRequest(BaseModel):
    user_id: str = Field(min_length=1, max_length=80)
    message: str = Field(min_length=1, max_length=5000)
    remember: bool = False\n    language: str = Field(default="en", pattern="^(he|en|ar|es|fr|ru|de|pt|hi|zh)$")


class CoreResponse(BaseModel):
    intent: str
    confidence: float
    response: str
    plan: list[str]
    memory_used: Optional[str] = None


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "OQYVA CORE",
        "version": "0.2.0"
    }


@app.post("/v1/core", response_model=CoreResponse)
def run_core(payload: CoreRequest):
    saved = memory.get(payload.user_id)

    try:
        result = analyze_request(payload.message, saved, payload.language)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="AI provider request failed or is not configured."
        ) from exc

    if payload.remember:
        memory.save(payload.user_id, payload.message)

    return CoreResponse(**result, memory_used=saved)
