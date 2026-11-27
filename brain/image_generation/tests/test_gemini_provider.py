from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from brain.image_generation.models import ImageGenerationRequest
from brain.image_generation.providers.gemini_provider import (
    GeminiImageProvider,
    ImageGenerationProviderError,
)


def create_provider(response=None, side_effect=None):
    client = Mock()

    if side_effect:
        client.models.generate_content.side_effect = side_effect
    else:
        client.models.generate_content.return_value = response

    return GeminiImageProvider(
        client=client,
        model="gemini-3.1-flash-image",
    ), client


def create_image_response():
    return SimpleNamespace(
        parts=[
            SimpleNamespace(
                inline_data=SimpleNamespace(
                    data=b"fake-image-data",
                    mime_type="image/png",
                )
            )
        ]
    )


def test_text_to_image_generation():
    provider, client = create_provider(
        response=create_image_response()
    )

    request = ImageGenerationRequest(
        user_id="user-1",
        brain_tier="starter",
        prompt="A futuristic AI laboratory",
    )

    result = provider.generate(request)

    assert result.provider == "gemini"
    assert result.model == "gemini-3.1-flash-image"
    assert len(result.images) == 1
    assert result.images[0].image_data == b"fake-image-data"
    assert result.images[0].mime_type == "image/png"

    client.models.generate_content.assert_called_once()


def test_reference_image_editing():
    provider, client = create_provider(
        response=create_image_response()
    )

    request = ImageGenerationRequest(
        user_id="user-1",
        brain_tier="starter",
        prompt="Change the background to a futuristic city",
        reference_image=b"reference-image-data",
        reference_mime_type="image/png",
    )

    result = provider.generate(request)

    assert len(result.images) == 1
    assert result.metadata["reference_image_used"] is True

    call_args = client.models.generate_content.call_args

    assert len(call_args.kwargs["contents"]) == 2


def test_empty_prompt_rejected():
    provider, _ = create_provider(
        response=create_image_response()
    )

    request = ImageGenerationRequest(
        user_id="user-1",
        brain_tier="starter",
        prompt="   ",
    )

    with pytest.raises(ValueError):
        provider.generate(request)


def test_api_failure_handled():
    provider, _ = create_provider(
        side_effect=RuntimeError("Simulated API failure")
    )

    request = ImageGenerationRequest(
        user_id="user-1",
        brain_tier="starter",
        prompt="Generate a futuristic city",
    )

    with pytest.raises(ImageGenerationProviderError):
        provider.generate(request)


def test_invalid_reference_mime_type_rejected():
    provider, _ = create_provider(
        response=create_image_response()
    )

    request = ImageGenerationRequest(
        user_id="user-1",
        brain_tier="starter",
        prompt="Edit this image",
        reference_image=b"fake-data",
        reference_mime_type="application/pdf",
    )

    with pytest.raises(ValueError):
        provider.generate(request)