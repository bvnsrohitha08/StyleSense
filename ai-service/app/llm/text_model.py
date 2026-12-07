"""Small text-generation wrapper used by AI feature services."""

from app.llm.groq_client import get_groq_client
from app.llm.model_registry import CHAT_MODEL


def generate_text(messages: list[dict[str, str]]) -> str:
    completion = get_groq_client().chat.completions.create(
        model=CHAT_MODEL,
        messages=messages,
        max_completion_tokens=900,
    )
    return (completion.choices[0].message.content or "").strip()
