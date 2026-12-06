from functools import lru_cache

from groq import Groq

from app.config import GROQ_API_KEY, GROQ_TIMEOUT_SECONDS


@lru_cache(maxsize=1)
def get_groq_client() -> Groq:
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is not configured")

    return Groq(
        api_key=GROQ_API_KEY,
        timeout=GROQ_TIMEOUT_SECONDS,
        max_retries=2,
    )
