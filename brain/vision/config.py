import os
from dataclasses import dataclass


@dataclass(frozen=True)
class VisionSettings:
    enabled: bool = True
    providers: tuple = ("openai", "gemini")
    gemini_model: str = "gemini-3.8-flash" 
    openai_model: str = ""  # verify the exact ID in AI Studio
    timeout_seconds: float = 20.0
    max_retries: int = 1
    max_images_per_message: int = 3
    max_workers: int = 8
    cache_max_items: int = 256

    @classmethod
    def from_env(cls) -> "VisionSettings":
        e = os.getenv
        return cls(
            enabled=e("VISION_ENABLED", "true").lower() == "true",
            providers=tuple(
            p.strip() for p in e("VISION_PROVIDERS", "openai,gemini").split(",") if p.strip()
            ),
            gemini_model=e("GEMINI_VISION_MODEL", "gemini-3.8-flash"),
            openai_model=e("OPENAI_VISION_MODEL", ""),
            timeout_seconds=float(e("VISION_TIMEOUT_SECONDS", "20")),
            max_retries=int(e("VISION_MAX_RETRIES", "1")),
            max_images_per_message=int(e("VISION_MAX_IMAGES", "3")),
            max_workers=int(e("VISION_MAX_WORKERS", "8")),
            cache_max_items=int(e("VISION_CACHE_MAX_ITEMS", "256")),
        )