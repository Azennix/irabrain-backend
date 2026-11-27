import logging
from typing import Optional
from brain.vision.openai_provider import OpenAIVisionProvider
from brain.vision.authorized_service import AuthorizedVisionService
from brain.vision.config import VisionSettings
from brain.vision.manager import VisionManager
from brain.vision.gemini_provider import GeminiVisionProvider

logger = logging.getLogger(__name__)


class VisionProviderFactory:
    _builders = {
        "gemini": lambda s: GeminiVisionProvider(model=s.gemini_model),
        "openai": lambda s: OpenAIVisionProvider(model=s.openai_model),
    }    

    @classmethod
    def create_service(cls, settings):
        import os
        if not settings.enabled:
            print("[VISION] disabled by VISION_ENABLED")
            return None

        print("[VISION SETTINGS] providers =", settings.providers,
              "| openai_model =", repr(settings.openai_model),
              "| OPENAI_API_KEY set =", bool(os.getenv("OPENAI_API_KEY")))

        providers = []
        for name in settings.providers:
            builder = cls._builders.get(name)
            if builder is None:
                print(f"[VISION] unknown provider: {name}")
                continue
            try:
                providers.append(builder(settings))
                print(f"[VISION] provider ready: {name}")
            except Exception as exc:
                print(f"[VISION] provider {name} DISABLED: {exc}")

        if not providers:
            return None
        return AuthorizedVisionService(VisionManager(providers, settings))