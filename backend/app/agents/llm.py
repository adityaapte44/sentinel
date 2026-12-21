"""Thin wrapper around the OpenAI Responses API for structured, schema-validated
agent outputs, with optional multimodal (image) input for the Vision Agent.
"""
import json
import logging

from openai import APIConnectionError, InternalServerError, OpenAI, OpenAIError, RateLimitError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import settings

logger = logging.getLogger(__name__)

_client: OpenAI | None = None


def get_client() -> OpenAI:
    global _client
    if not settings.OPENAI_API_KEY:
        raise OpenAIError("OPENAI_API_KEY is not set")
    if _client is None:
        _client = OpenAI(api_key=settings.OPENAI_API_KEY)
    return _client


@retry(
    # Only failures that can pass on their own; a bad key or request fails the same way every time.
    retry=retry_if_exception_type((APIConnectionError, InternalServerError, RateLimitError)),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=20),
    reraise=True,
)
def run_structured(
    *,
    system_prompt: str,
    user_text: str,
    schema: dict,
    schema_name: str,
    image_urls: list[str] | None = None,
    model: str | None = None,
) -> dict:
    """Calls the Responses API and returns a dict validated against `schema`."""
    client = get_client()

    user_content: list[dict] = [{"type": "input_text", "text": user_text}]
    for url in image_urls or []:
        user_content.append({"type": "input_image", "image_url": url, "detail": "auto"})

    response = client.responses.create(
        model=model or settings.OPENAI_MODEL,
        input=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        text={
            "format": {
                "type": "json_schema",
                "name": schema_name,
                "schema": schema,
                "strict": True,
            }
        },
    )
    return json.loads(response.output_text)


def run_text(*, system_prompt: str, user_text: str, model: str | None = None) -> str:
    client = get_client()
    response = client.responses.create(
        model=model or settings.OPENAI_MODEL,
        input=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text},
        ],
    )
    return response.output_text
