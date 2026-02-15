import json
from typing import Any

import anthropic

from app.config import get_settings

settings = get_settings()


def call_claude_for_prediction(prompt: str) -> dict[str, Any]:
    """
    Calls Claude with the bracket prediction prompt.
    Returns parsed JSON dict.
    Raises ValueError if JSON parsing fails.
    """
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    message = client.messages.create(
        model=settings.claude_model,
        max_tokens=8192,
        temperature=1,  # Required by API for extended thinking / best for structured output
        system=(
            "You are an expert NBA analyst. "
            "You always respond with valid JSON only — no markdown code blocks, "
            "no explanatory text outside the JSON structure."
        ),
        messages=[{"role": "user", "content": prompt}],
    )

    raw_text = message.content[0].text.strip()

    # Strip markdown fences if Claude adds them despite instructions
    if raw_text.startswith("```"):
        parts = raw_text.split("```")
        # parts[1] is between first pair of fences
        raw_text = parts[1]
        if raw_text.startswith("json"):
            raw_text = raw_text[4:]
        raw_text = raw_text.strip()

    try:
        return json.loads(raw_text)
    except json.JSONDecodeError as e:
        # Try to extract JSON object from surrounding text
        start = raw_text.find("{")
        end = raw_text.rfind("}") + 1
        if start != -1 and end > start:
            try:
                return json.loads(raw_text[start:end])
            except json.JSONDecodeError:
                pass
        raise ValueError(
            f"Claude returned invalid JSON: {e}\nRaw response (first 1000 chars):\n{raw_text[:1000]}"
        )
