class MockProvider:
    """Safe local fallback when no paid model API is configured."""
    def generate(self, system_prompt: str, user_message: str) -> str:
        return (
            "מצב הדגמה: חיבור מודל AI חיצוני עדיין לא הוגדר. "
            "קיבלתי את הבקשה: " + user_message
        )
