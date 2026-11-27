from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass(frozen=True)
class ImageGenerationRequest:
    """Provider-independent request for image generation or editing."""

    user_id: str
    brain_tier: str
    prompt: str

    model: Optional[str] = None
    aspect_ratio: Optional[str] = None
    resolution: Optional[str] = None

    reference_image: Optional[bytes] = None
    reference_mime_type: Optional[str] = None

    request_id: Optional[str] = None


@dataclass
class GeneratedImage:
    """A generated image returned by an AI provider."""

    image_data: bytes
    mime_type: str

    width: Optional[int] = None
    height: Optional[int] = None


@dataclass
class ImageGenerationResult:
    """Standardized result independent of the underlying provider."""

    images: list[GeneratedImage]

    provider: str
    model: str

    metadata: dict[str, Any] = field(default_factory=dict)