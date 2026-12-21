import base64
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from openai import OpenAI
from .base import AIProvider


class OpenAIProvider(AIProvider):
    """OQYVA connection to OpenRouter."""

    def __init__(self):
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY is missing")

        self.api_key = api_key
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
            timeout=float(os.getenv("OQYVA_REQUEST_TIMEOUT", "45")),
            max_retries=int(os.getenv("OQYVA_MAX_RETRIES", "1")),
        )
        self.model = os.getenv("OQYVA_MODEL", "openrouter/free")
        self.max_tokens = int(os.getenv("OQYVA_MAX_RESPONSE_TOKENS", "1200"))

    def generate(self, system_prompt: str, user_message: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            max_tokens=self.max_tokens,
            temperature=0.65,
        )
        answer = response.choices[0].message.content
        if not isinstance(answer, str) or not answer.strip():
            raise RuntimeError("The AI provider returned an empty response")
        return answer.strip()

    def transcribe(self, audio_bytes: bytes, audio_format: str, language: str) -> str:
        supported_formats = {"webm", "mp4", "wav", "ogg", "mp3", "m4a", "aac", "flac"}
        if audio_format not in supported_formats:
            raise ValueError("Unsupported audio format")
        if not audio_bytes:
            raise ValueError("Audio is empty")

        payload = {
            "model": os.getenv("OQYVA_STT_MODEL", "openai/whisper-1"),
            "input_audio": {
                "data": base64.b64encode(audio_bytes).decode("ascii"),
                "format": audio_format,
            },
            "language": language,
        }
        request = Request(
            "https://openrouter.ai/api/v1/audio/transcriptions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=55) as response:
                result = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"OpenRouter transcription HTTP {exc.code}: {body[:500]}"
            ) from exc
        except URLError as exc:
            raise RuntimeError(
                f"Could not reach OpenRouter transcription service: {exc.reason}"
            ) from exc

        text = result.get("text", "")
        if not isinstance(text, str):
            raise RuntimeError("OpenRouter returned an invalid transcription response")
        return text.strip()
