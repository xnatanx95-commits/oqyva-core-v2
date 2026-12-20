from typing import Protocol

class AIProvider(Protocol):
    def generate(self, system_prompt: str, user_message: str) -> str:
        ...
