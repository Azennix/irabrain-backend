import os
from typing import Optional

from google import genai
from google.genai import types

from brain.image_generation.models import (
    GeneratedImage,
    ImageGenerationRequest,
    ImageGenerationResult,
)
from brain.image_generation.service import ImageGenerationService


class ImageGenerationProviderError(Exception):
    """Raised when an image provider fails to generate an image."""


class GeminiImageProvider(ImageGenerationService):
    """
    Gemini implementation of IRABrain's image generation interface.

    Supports:
    - Text-to-image generation
    - Reference-image editing
    - Aspect-ratio configuration
    - Image-resolution configuration
    - Image usage metadata extraction
    """

    DEFAULT_MODEL = "gemini-3.1-flash-image"

    SUPPORTED_IMAGE_TYPES = {
        "image/png",
        "image/jpeg",
        "image/webp",
    }

    SUPPORTED_RESOLUTIONS = {
        "1K",
        "2K",
        "4K",
    }

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        client=None,
    ):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model = model or self.DEFAULT_MODEL

        if client is not None:
            self.client = client
        else:
            if not self.api_key:
                raise ValueError(
                    "GEMINI_API_KEY is not configured."
                )

            self.client = genai.Client(
                api_key=self.api_key
            )

    def generate(
        self,
        request: ImageGenerationRequest,
    ) -> ImageGenerationResult:

        if request is None:
            raise ValueError(
                "Image generation request is required."
            )

        if not request.prompt or not request.prompt.strip():
            raise ValueError(
                "Image generation prompt cannot be empty."
            )

        model = request.model or self.model

        # =================================================
        # BUILD REQUEST CONTENT
        # =================================================

        contents = [
            request.prompt.strip()
        ]

        # Reference-image editing support.
        if request.reference_image is not None:

            if not request.reference_mime_type:
                raise ValueError(
                    "Reference image MIME type is required."
                )

            if (
                request.reference_mime_type
                not in self.SUPPORTED_IMAGE_TYPES
            ):
                raise ValueError(
                    "Unsupported reference image format."
                )

            contents.append(
                types.Part.from_bytes(
                    data=request.reference_image,
                    mime_type=request.reference_mime_type,
                )
            )

        # =================================================
        # IMAGE CONFIGURATION
        # =================================================

        image_config_options = {}

        if request.aspect_ratio:
            image_config_options["aspect_ratio"] = (
                request.aspect_ratio
            )

        resolution = (
            request.resolution.upper()
            if request.resolution
            else "1K"
        )

        if resolution not in self.SUPPORTED_RESOLUTIONS:
            raise ValueError(
                "Unsupported image resolution. "
                "Use 1K, 2K, or 4K."
            )

        image_config_options["image_size"] = resolution

        config_options = {
            "response_modalities": ["IMAGE"],
            "image_config": types.ImageConfig(
                **image_config_options
            ),
        }

        config = types.GenerateContentConfig(
            **config_options
        )

        # =================================================
        # CALL GEMINI
        # =================================================

        try:
            response = self.client.models.generate_content(
                model=model,
                contents=contents,
                config=config,
            )

        except Exception as exc:
            raise ImageGenerationProviderError(
                "Gemini image generation request failed."
            ) from exc

        # =================================================
        # EXTRACT GENERATED IMAGES
        # =================================================

        generated_images = []

        for part in response.parts or []:

            if part.inline_data is None:
                continue

            image_bytes = part.inline_data.data
            mime_type = part.inline_data.mime_type

            if not image_bytes or not mime_type:
                continue

            generated_images.append(
                GeneratedImage(
                    image_data=image_bytes,
                    mime_type=mime_type,
                )
            )

        if not generated_images:
            raise ImageGenerationProviderError(
                "Gemini returned no generated image."
            )

        # =================================================
        # EXTRACT USAGE METADATA
        # =================================================

        usage_metadata = getattr(
            response,
            "usage_metadata",
            None,
        )

        usage = {
            "text_input_tokens": 0,
            "image_input_tokens": 0,
            "text_output_tokens": 0,
            "image_output_tokens": 0,
            "thoughts_tokens": 0,
            "total_tokens": 0,
        }

        if usage_metadata is not None:

            usage["total_tokens"] = (
                getattr(
                    usage_metadata,
                    "total_token_count",
                    0,
                ) or 0
            )

            usage["thoughts_tokens"] = (
                getattr(
                    usage_metadata,
                    "thoughts_token_count",
                    0,
                ) or 0
            )

            # Input modality breakdown.
            for item in (
                getattr(
                    usage_metadata,
                    "prompt_tokens_details",
                    None,
                ) or []
            ):

                modality = getattr(
                    item,
                    "modality",
                    None,
                )

                modality = getattr(
                    modality,
                    "value",
                    modality,
                )

                count = getattr(
                    item,
                    "token_count",
                    0,
                ) or 0

                if modality == "TEXT":
                    usage["text_input_tokens"] += count

                elif modality == "IMAGE":
                    usage["image_input_tokens"] += count

            # Output modality breakdown.
            for item in (
                getattr(
                    usage_metadata,
                    "candidates_tokens_details",
                    None,
                ) or []
            ):

                modality = getattr(
                    item,
                    "modality",
                    None,
                )

                modality = getattr(
                    modality,
                    "value",
                    modality,
                )

                count = getattr(
                    item,
                    "token_count",
                    0,
                ) or 0

                if modality == "TEXT":
                    usage["text_output_tokens"] += count

                elif modality == "IMAGE":
                    usage["image_output_tokens"] += count

        # =================================================
        # RESULT METADATA
        # =================================================

        metadata = {
            "request_id": request.request_id,
            "operation": "image_generation",
            "reference_image_used": (
                request.reference_image is not None
            ),
            "resolution": resolution,
            "image_count": len(generated_images),
            "usage": usage,
        }

        return ImageGenerationResult(
            images=generated_images,
            provider="gemini",
            model=model,
            metadata=metadata,
        )