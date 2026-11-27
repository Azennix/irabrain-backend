from decimal import Decimal

import pytest

from brain.recharge.cost.openai_cost_source import (
    OpenAICostSource,
    OpenAIModelPricing,
)
from brain.recharge.models import BrainUsageContext


@pytest.fixture
def source():
    return OpenAICostSource(
        model_pricing={
            "test-model": OpenAIModelPricing(
                input_cost_per_million=Decimal("1.00"),
                output_cost_per_million=Decimal("2.00"),
                cached_input_cost_per_million=Decimal("0.10"),
            )
        },
        version="test-v1",
    )


def make_context(**overrides):
    values = {
        "request_id": "test-request",
        "provider": "openai",
        "model": "test-model",
        "input_tokens": 1000,
        "output_tokens": 500,
        "cached_tokens": 200,
        "reasoning_tokens": 100,
    }
    values.update(overrides)
    return BrainUsageContext(**values)


def test_calculates_model_cost(source):
    result = source.resolve(make_context())

    expected = (
        Decimal("800") * Decimal("1.00") / Decimal("1000000")
        + Decimal("200") * Decimal("0.10") / Decimal("1000000")
        + Decimal("500") * Decimal("2.00") / Decimal("1000000")
    )

    assert result.amount == expected
    assert result.currency == "USD"
    assert result.source == "openai"


def test_reasoning_tokens_are_not_double_counted(source):
    result = source.resolve(make_context())

    assert result.metadata["output_tokens"] == 500
    assert result.metadata["reasoning_tokens"] == 100
    assert result.metadata["reasoning_included_in_output"] is True


def test_ignores_other_providers(source):
    result = source.resolve(
        make_context(provider="deepseek")
    )

    assert result is None


def test_rejects_unknown_model(source):
    with pytest.raises(ValueError, match="No configured OpenAI pricing"):
        source.resolve(
            make_context(model="unknown-model")
        )


def test_rejects_cached_tokens_above_input(source):
    with pytest.raises(ValueError, match="Cached tokens"):
        source.resolve(
            make_context(
                input_tokens=100,
                cached_tokens=200,
            )
        )


def test_rejects_negative_tokens(source):
    with pytest.raises(ValueError, match="negative"):
        source.resolve(
            make_context(input_tokens=-1)
        )
