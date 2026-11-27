import os
from typing import Optional

from google import genai
from google.genai import types

from brain.vision.errors import VisionInputError, VisionProviderError
from brain.vision.models import VisionRequest, VisionResult
from brain.vision.service import VisionUnderstandingService


class GeminiVisionProvider(VisionUnderstandingService):
    """Understands images only. Never generates images."""

    SUPPORTED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp", "image/gif"}

    SYSTEM_INSTRUCTION = (
        "You are the vision module of IRA. Describe what is visible, "
        "read any text, code, handwriting or document content exactly, "
        "and answer the user's question about the image. Be factual. "
        "If something is unclear, say so instead of guessing."
    )

    def __init__(self, api_key: Optional[str] = None,
        model: str = "gemini-3.8-flash",
        client=None):
        self.model = model
        if client is not None:
            self.client = client
        else:
            api_key = api_key or os.getenv("GEMINI_API_KEY")
            if not api_key:
                raise ValueError("GEMINI_API_KEY is not configured.")
            self.client = genai.Client(api_key=api_key)

    def understand(self, request: VisionRequest) -> VisionResult:
        if not request.image_bytes:
            raise VisionInputError("Image data is required.")
        if request.mime_type not in self.SUPPORTED_IMAGE_TYPES:
            raise VisionInputError("Unsupported image format.")

        prompt = (request.prompt or "").strip() or (
            "Describe this image in detail and read any text in it."
        )
        model = request.model or self.model

        try:
            response = self.client.models.generate_content(
                model=model,
                contents=[
                    types.Part.from_bytes(
                        data=request.image_bytes,
                        mime_type=request.mime_type,
                    ),
                    prompt,
                ],
                config=types.GenerateContentConfig(
                    system_instruction=self.SYSTEM_INSTRUCTION,
                    max_output_tokens=1024,
                    temperature=0.2,
                ),
            )
        except Exception as exc:
            code = getattr(exc, "code", None)
            retryable = code in (429, 500, 502, 503, 504) or code is None
            print(f"[GEMINI VISION ERROR] {type(exc).__name__}: {exc}")
            raise VisionProviderError(
                "Gemini vision request failed.", retryable=retryable
            )    from exc

        text = (getattr(response, "text", None) or "").strip()
        if not text:
            raise VisionProviderError("Gemini returned no description.")

        return VisionResult(
            text=text,
            provider="gemini",
            model=model,
            metadata={"request_id": request.request_id},
        )