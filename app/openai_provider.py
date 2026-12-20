import os
from openai import OpenAI
from .base import AIProvider

class OpenAIProvider:
    """Real model adapter. API key stays on the server, never in the app."""
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is missing")
        self.client = OpenAI(api_key=api_key)
        self.model = os.getenv("OQYVA_MODEL", "gpt-4.1-mini")

    def generate(self, system_prompt: str, user_message: str) -> str:
        response = self.client.responses.create(
            model=self.model,
            instructions=system_prompt,
            input=user_message,
        )
        return response.output_text
