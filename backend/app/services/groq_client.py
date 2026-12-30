import json
import logging
from typing import Optional
from groq import Groq
from pydantic import BaseModel, Field

from backend.app.config import settings

logger = logging.getLogger("mock-hr-interview.groq")

class LLMScoreResponse(BaseModel):
    score: int = Field(ge=1, le=4, description="Score from 1 to 4 according to the rubric")
    reason: str = Field(min_length=10, description="Detailed evidence-backed explanation citing the transcript against the rubric")

def get_client() -> Optional[Groq]:
    if not settings.GROQ_API_KEY:
        return None
    return Groq(api_key=settings.GROQ_API_KEY)

def generate_score(prompt: str) -> LLMScoreResponse:
    """Call Groq API with structured JSON output enforcing LLMScoreResponse schema.
    Tries configured model, then automatically falls back to active alternative models."""
    client = get_client()
    if not client:
        raise RuntimeError("GROQ_API_KEY is not configured in environment or settings.")

    models_to_try = [
        settings.GROQ_MODEL,
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
        "qwen/qwen3.8-27b",
        "llama-3.3-70b-versatile",
        "llama-3.1-8b-instant",
    ]
    seen = set()
    models_to_try = [m for m in models_to_try if m and not (m in seen or seen.add(m))]

    system_instruction = (
        "You are an expert, objective interview evaluator for a hiring team. "
        "Evaluate the candidate submission strictly based on the rubric. "
        "You must respond in valid JSON format only, conforming exactly to this schema:\n"
        '{"score": <integer from 1 to 4>, "reason": "<clear explanation citing candidate transcript against rubric>"}'
    )

    last_error = None
    for model_name in models_to_try:
        try:
            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
            )

            if response and response.choices and response.choices[0].message.content:
                content = response.choices[0].message.content.strip()
                data = json.loads(content)
                return LLMScoreResponse.model_validate(data)
        except Exception as e:
            logger.warning(f"Groq model {model_name} failed: {e}. Trying next available model...")
            last_error = e

    logger.error(f"All Groq models failed. Last error: {last_error}")
    raise last_error or RuntimeError("Failed to evaluate with any available Groq model.")
