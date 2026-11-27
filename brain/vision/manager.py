import hashlib
import logging
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from typing import Optional

from brain.vision.cache import InMemoryVisionCache, VisionCache
from brain.vision.config import VisionSettings
from brain.vision.errors import VisionError, VisionInputError, VisionProviderError
from brain.vision.models import VisionRequest, VisionResult
from brain.vision.service import VisionUnderstandingService

logger = logging.getLogger(__name__)


class VisionManager(VisionUnderstandingService):

    def __init__(self, providers: list, settings: VisionSettings,
                 cache: Optional[VisionCache] = None):
        if not providers:
            raise ValueError("At least one vision provider is required.")
        self.providers = providers
        self.settings = settings
        self.cache = cache or InMemoryVisionCache(settings.cache_max_items)
        self._executor = ThreadPoolExecutor(
            max_workers=settings.max_workers, thread_name_prefix="vision"
        )

    @staticmethod
    def _key(request: VisionRequest) -> str:
        h = hashlib.sha256()
        h.update(request.image_bytes)
        h.update(request.mime_type.encode())
        h.update((request.prompt or "").strip().encode())
        return h.hexdigest()

    def understand(self, request: VisionRequest) -> VisionResult:
        key = self._key(request)
        cached = self.cache.get(key)
        if cached is not None:
            return cached

        last_error: Optional[VisionError] = None

        for provider in self.providers:
            for attempt in range(self.settings.max_retries + 1):
                try:
                    result = self._executor.submit(
                        provider.understand, request
                    ).result(timeout=self.settings.timeout_seconds)
                except VisionInputError:
                    raise
                except VisionError as exc:
                    last_error = exc
                    logger.warning("Vision attempt %d failed: %s", attempt + 1, exc)
                    if not exc.retryable:
                        break
                except FutureTimeout:
                    last_error = VisionProviderError("Vision timed out.", retryable=True)
                except Exception as exc:
                    last_error = VisionProviderError(str(exc))
                    break
                else:
                    self.cache.set(key, result)
                    return result

        raise last_error or VisionProviderError("All vision providers failed.")