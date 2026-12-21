import os
from openai import OpenAI
from .base import AIProvider


class OpenAIProvider(AIProvider):
    """OQYVA connection to OpenRouter."""

    def __init__(self):
        api_key = os.getenv("OPENROUTER_API_KEY")

        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY is missing")

        self.client = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1"
        )

        self.model = os.getenv("OQYVA_MODEL", "openrouter/free")

    def generate(self, system_prompt: str, user_message: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ]
        )

        return response.choices[0].message.content or ""

    def transcribe(self, audio_bytes: bytes, audio_format: str, language: str) -> str:
        content_types = {
            "webm": "audio/webm",
            "mp4": "audio/mp4",
            "wav": "audio/wav",
            "ogg": "audio/ogg",
            "mp3": "audio/mpeg",
            "m4a": "audio/mp4",
            "aac": "audio/aac",
            "flac": "audio/flac",
        }
        if audio_format not in content_types:
            raise ValueError("Unsupported audio format")

        response = self.client.audio.transcriptions.create(
            model=os.getenv("OQYVA_STT_MODEL", "openai/whisper-large-v3-turbo"),
            file=(f"voice.{audio_format}", audio_bytes, content_types[audio_format]),
            language=language,
        )
        return response.text or ""
