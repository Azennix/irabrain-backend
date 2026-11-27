from unittest.mock import Mock

import pytest

from brain.image_generation.authorized_service import (
    AuthorizedImageGenerationService,
)
from brain.image_generation.models import (
    ImageGenerationRequest,
    ImageGenerationResult,
)


def create_request(tier):
    return ImageGenerationRequest(
        user_id="test-user",
        brain_tier=tier,
        prompt="Generate a futuristic AI laboratory",
    )


def test_hippocampus_can_generate_images():
    provider = Mock()
    provider.generate.return_value = ImageGenerationResult(
        images=[],
        provider="gemini",
        model="gemini-3.1-flash-image",
    )

    service = AuthorizedImageGenerationService(provider)

    service.generate(create_request("hippocampus"))

    provider.generate.assert_called_once()


def test_thalamus_cannot_generate_images():
    provider = Mock()
    service = AuthorizedImageGenerationService(provider)

    with pytest.raises(PermissionError):
        service.generate(create_request("thalamus"))

    provider.generate.assert_not_called()


def test_invalid_tier_is_rejected():
    provider = Mock()
    service = AuthorizedImageGenerationService(provider)

    with pytest.raises(PermissionError):
        service.generate(create_request("invalid_tier"))

    provider.generate.assert_not_called()