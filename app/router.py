from typing import Optional
from .providers.mock_provider import MockProvider

SYSTEM_PROMPT = """You are OQYVA CORE, the central intelligence engine of the OQYVA app.
Understand the user's request, respond in the user's language, be clear and concise.
Do not claim to have generated media or performed actions unless a connected tool confirms it.
If the request needs image/video generation and no such tool is connected, explain that clearly.
Do not invent facts. Ask one focused clarification question only when necessary.
"""


def get_provider():
    import os
    mode = os.getenv("OQYVA_PROVIDER", "openai").lower()
    if mode == "mock":
        return MockProvider()
    if mode == "openai":
        from .providers.openai_provider import OpenAIProvider
        return OpenAIProvider()
    raise RuntimeError("Unsupported OQYVA_PROVIDER. Use 'openai' or 'mock'.")


def analyze_request(message: str, memory: Optional[str] = None, language: str = "en"):
    provider = get_provider()
    contextual_message = message
    if memory:
        contextual_message = (
            "User-approved saved context (may be relevant):\n"
            + memory + "\n\nCurrent request:\n" + message
        )

    language_names = {
        "he": "Hebrew",
        "en": "English",
        "ar": "Arabic",
        "es": "Spanish",
        "fr": "French",
        "ru": "Russian",
        "de": "German",
        "pt": "Portuguese",
        "hi": "Hindi",
        "zh": "Chinese",
    }
    selected_language = language_names.get(language, "English")
    language_prompt = (
        f"\nThe selected OQYVA interface language is {selected_language}. "
        f"Reply in {selected_language}, unless the user explicitly asks for another language. "
        "Keep names, code, and quoted source text in their original form when appropriate."
    )
    answer = provider.generate(SYSTEM_PROMPT + language_prompt, contextual_message)
    return {
        "intent": "assistant_request",
        "confidence": 1.0,
        "response": answer,
        "plan": [
            "לקבל את בקשת המשתמש",
            "להוסיף הקשר שהמשתמש אישר לשמור, אם קיים",
            "לשלוח בקשה למנוע ה-AI שהוגדר",
            "להחזיר תשובה לאפליקציה",
        ],
    }
