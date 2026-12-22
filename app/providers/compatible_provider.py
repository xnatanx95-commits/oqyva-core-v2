import os

from openai import OpenAI


class CompatibleProvider:
    """Provider for any OpenAI-compatible chat-completions endpoint.

    Configure OQYVA_BASE_URL, OQYVA_MODEL, and OQYVA_API_KEY.
    The API key is read only on the backend.
    """

    def __init__(self):
        base_url = os.getenv("OQYVA_BASE_URL")
        api_key = os.getenv("OQYVA_API_KEY")
        self.model = os.getenv("OQYVA_MODEL")

        if not base_url:
            raise RuntimeError("OQYVA_BASE_URL is missing")
        if not self.model:
            raise RuntimeError("OQYVA_MODEL is missing")
        if not api_key:
            raise RuntimeError("OQYVA_API_KEY is missing")

        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=float(os.getenv("OQYVA_REQUEST_TIMEOUT", "45")),
            max_retries=int(os.getenv("OQYVA_MAX_RETRIES", "1")),
        )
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
