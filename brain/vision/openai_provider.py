import base64
import os
from typing import Optional

from openai import OpenAI

from brain.vision.errors import VisionInputError, VisionProviderError
from brain.vision.models import VisionRequest, VisionResult
from brain.vision.service import VisionUnderstandingService


class OpenAIVisionProvider(VisionUnderstandingService):
    """Understands images only. Never generates images."""

    SUPPORTED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp", "image/gif"}

    INSTRUCTIONS = (
        "You are the vision module of IRA. Describe what is visible, "
        "read any text, code, handwriting or document content exactly, "
        "and answer the user's question about the image. Be factual. "
        "If something is unclear, say so instead of guessing."
    )

    def __init__(self, model: str, api_key: Optional[str] = None, client=None):
        if not model:
            raise ValueError("OPENAI_VISION_MODEL is not configured.")
        self.model = model
        if client is not None:
            self.client = client
        else:
            api_key = api_key or os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY is not configured.")
            self.client = OpenAI(api_key=api_key, timeout=45.0, max_retries=0)

    def understand(self, request: VisionRequest) -> VisionResult:
        if not request.image_bytes:
            raise VisionInputError("Image data is required.")
        if request.mime_type not in self.SUPPORTED_IMAGE_TYPES:
            raise VisionInputError("Unsupported image format.")

        prompt = (request.prompt or "").strip() or (
            "Describe this image in detail and read any text in it."
        )
        model = request.model or self.model
        b64 = base64.b64encode(request.image_bytes).decode("ascii")

        print(f"[VISION] OpenAI using model: {model}")

        try:
            response = self.client.responses.create(
                model=model,
                instructions=self.INSTRUCTIONS,
                input=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "input_text", "text": prompt},
                            {
                                "type": "input_image",
                                "image_url": f"data:{request.mime_type};base64,{b64}",
                            },
                        ],
                    }
                ],
                
                max_output_tokens=3000,
                reasoning={"effort": "minimal"},
            )
        except Exception as exc:
            status = getattr(exc, "status_code", None)
            retryable = status in (429, 500, 502, 503, 504) or status is None
            print(f"[OPENAI VISION ERROR] {type(exc).__name__}: {exc}")
            raise VisionProviderError(
                "OpenAI vision request failed.", retryable=retryable
            ) from exc

        text = (getattr(response, "output_text", None) or "").strip()
        if not text:
            raise VisionProviderError("OpenAI returned no description.")

        usage = getattr(response, "usage", None)
        return VisionResult(
            text=text,
            provider="openai",
            model=model,
            metadata={
                "request_id": request.request_id,
                "usage": {
                    "input_tokens": getattr(usage, "input_tokens", 0) or 0,
                    "output_tokens": getattr(usage, "output_tokens", 0) or 0,
                },
            },
        )