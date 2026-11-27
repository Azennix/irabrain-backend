from abc import ABC, abstractmethod

from brain.vision.models import VisionRequest, VisionResult


class VisionUnderstandingService(ABC):
    """Provider-independent image understanding contract."""

    @abstractmethod
    def understand(self, request: VisionRequest) -> VisionResult:
        raise NotImplementedError