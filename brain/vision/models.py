from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass(frozen=True)
class VisionRequest:
    user_id: str
    brain_tier: str
    image_bytes: bytes
    mime_type: str
    prompt: str
    model: Optional[str] = None
    request_id: Optional[str] = None


@dataclass
class VisionResult:
    text: str
    provider: str
    model: str
    metadata: dict[str, Any] = field(default_factory=dict)