from abc import ABC, abstractmethod

from brain.image_generation.models import (
    ImageGenerationRequest,
    ImageGenerationResult,
)


class ImageGenerationService(ABC):
    """
    Provider-independent image generation contract.

    Implementations may use Gemini or another image provider.

    The same generate() method supports:
    - Text-to-image generation
    - Image editing using a reference image
    """

    @abstractmethod
    def generate(
        self,
        request: ImageGenerationRequest,
    ) -> ImageGenerationResult:
        """
        Generate or edit an image.

        When request.reference_image is provided,
        the provider should use it as an editing input.
        """
        raise NotImplementedError