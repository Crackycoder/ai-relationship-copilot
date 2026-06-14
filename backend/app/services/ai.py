import json
import re
from collections import Counter
from typing import Any

from openai import AsyncOpenAI
from pydantic import BaseModel

from app.core.config import settings


class AIService:
    def __init__(self) -> None:
        self.client = AsyncOpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None

    async def structured(self, *, system: str, user: str, schema: type[BaseModel]) -> BaseModel | None:
        if not self.client:
            return None
        try:
            response = await self.client.responses.parse(
                model=settings.openai_model,
                input=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                text_format=schema,
            )
            return response.output_parsed
        except Exception:
            # API failures should not make core chat data inaccessible.
            return None


ai_service = AIService()


def local_style_profile(samples: list[str]) -> dict[str, Any]:
    text = " ".join(samples)
    words = re.findall(r"\b[\w']+\b", text.lower())
    avg_words = round(sum(len(re.findall(r"\b[\w']+\b", sample)) for sample in samples) / len(samples), 1)
    emojis = re.findall(r"[^\x00-\x7F]", text)
    common = [word for word, count in Counter(words).most_common(12) if count > 1 and len(word) > 2][:6]
    return {
        "average_message_words": avg_words,
        "capitalization": "mostly lowercase" if sum(c.islower() for c in text) > 3 * sum(c.isupper() for c in text) else "mixed",
        "emoji_frequency": "frequent" if len(emojis) / len(samples) > 0.5 else "occasional" if emojis else "rare",
        "punctuation": "expressive" if text.count("!") + text.count("?") > len(samples) else "minimal",
        "common_phrases": common,
        "description": f"Concise messages averaging {avg_words} words with natural, conversational phrasing.",
    }


def extract_json(value: str) -> Any:
    match = re.search(r"```(?:json)?\s*(.*?)```", value, re.DOTALL)
    return json.loads(match.group(1) if match else value)

