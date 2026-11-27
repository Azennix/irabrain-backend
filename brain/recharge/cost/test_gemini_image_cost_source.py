from decimal import Decimal

import pytest

from brain.recharge.models import BrainUsageContext
from brain.recharge.config.pricing import GeminiImageModelPricing
from brain.recharge.cost.gemini_image_cost_source import (
    GeminiImageCostSource,
)


@pytest.fixture
def cost_source():
    return GeminiImageCostSource(
        model_pricing={
            "gemini-3.1-flash-image": GeminiImageModelPricing(
                input_cost_per_million=Decimal("0.50"),
                output_cost_per_million=Decimal("3.00"),
                image_output_cost_per_million=Decimal("60.00"),
            )
        },
        version="test-v1",
    )


def create_context(
    provider="gemini",
    model="gemini-3.1-flash-image",
    metadata=None,
):
    return BrainUsageContext(
        request_id="test-request-001",
        user_id=1,
        provider=provider,
        model=model,
        metadata=metadata or {
            "operation": "image_generation",
            "resolution": "1K",
            "image_count": 1,
            "usage": {
                "text_input_tokens": 1000,
                "image_input_tokens": 0,
                "text_output_tokens": 100,
                "image_output_tokens": 2580,
                "thoughts_tokens": 0,
                "total_tokens": 3680,
            },
        },
    )


def test_calculates_gemini_image_cost(cost_source):
    context = create_context()

    result = cost_source.resolve(context)

    expected = (
        Decimal("1000") * Decimal("0.50") / Decimal("1000000")
        + Decimal("100") * Decimal("3.00") / Decimal("1000000")
        + Decimal("2580") * Decimal("60.00") / Decimal("1000000")
    )

    assert result.amount == expected
    assert result.currency == "USD"
    assert result.source == "gemini_image"
    assert result.version == "test-v1"


def test_ignores_other_providers(cost_source):
    context = create_context(provider="deepseek")

    assert cost_source.resolve(context) is None


def test_ignores_normal_gemini_text_requests(cost_source):
    context = create_context(
        metadata={
            "operation": "chat",
            "usage": {
                "text_input_tokens": 100,
                "image_output_tokens": 0,
            },
        }
    )

    assert cost_source.resolve(context) is None


def test_rejects_missing_usage_metadata(cost_source):
    context = create_context(
        metadata={
            "operation": "image_generation",
        }
    )

    with pytest.raises(ValueError):
        cost_source.resolve(context)


def test_rejects_unknown_model(cost_source):
    context = create_context(
        model="unknown-gemini-image-model"
    )

    with pytest.raises(ValueError):
        cost_source.resolve(context)


def test_rejects_negative_token_counts(cost_source):
    context = create_context(
        metadata={
            "operation": "image_generation",
            "usage": {
                "text_input_tokens": -100,
                "image_input_tokens": 0,
                "text_output_tokens": 0,
                "image_output_tokens": 100,
                "thoughts_tokens": 0,
            },
        }
    )

    with pytest.raises(ValueError):
        cost_source.resolve(context)