from decimal import Decimal

from brain.recharge.config import DEV_BRAIN_RECHARGE_CONFIG

from brain.recharge.cost.cost_resolver import ExecutionCostResolver

from brain.recharge.cost.deepseek_cost_source import (
    DeepSeekCostSource,
)

from brain.recharge.cost.openai_cost_source import (
    OpenAICostSource,
)

from brain.recharge.cost.claude_cost_source import (
    ClaudeCostSource,
)

from brain.recharge.models import BrainUsageContext


def create_multi_provider_resolver():
    config = DEV_BRAIN_RECHARGE_CONFIG

    return ExecutionCostResolver(
        sources=[
            DeepSeekCostSource(
                input_cost_per_million=(
                    config.deepseek.input_cost_per_million
                ),
                output_cost_per_million=(
                    config.deepseek.output_cost_per_million
                ),
                cached_input_cost_per_million=(
                    config.deepseek.cached_input_cost_per_million
                ),
                version=config.deepseek.version,
            ),

            OpenAICostSource(
                model_pricing=config.openai.models,
                version=config.openai.version,
            ),

            ClaudeCostSource(
                model_pricing=config.claude.models,
                version=config.claude.version,
            ),
        ]
    )


def test_resolver_selects_openai_cost_source():
    resolver = create_multi_provider_resolver()

    context = BrainUsageContext(
        request_id="openai-resolver-test-001",
        user_id=1001,
        provider="openai",
        model="gpt-6-astra",
        input_tokens=1000,
        output_tokens=500,
        cached_tokens=100,
    )

    result = resolver.resolve(context)

    expected = (
        Decimal("900") * Decimal("10")
        + Decimal("100") * Decimal("1")
        + Decimal("500") * Decimal("50")
    ) / Decimal("1000000")

    assert result.amount == expected
    assert result.currency == "USD"
    assert result.source == "openai"


def test_resolver_selects_deepseek_cost_source():
    config = DEV_BRAIN_RECHARGE_CONFIG
    resolver = create_multi_provider_resolver()

    context = BrainUsageContext(
        request_id="deepseek-resolver-test-001",
        user_id=1001,
        provider="deepseek",
        model="deepseek-flash",
        input_tokens=1000,
        output_tokens=500,
    )

    result = resolver.resolve(context)

    expected = (
        Decimal("1000") * config.deepseek.input_cost_per_million
        + Decimal("500") * config.deepseek.output_cost_per_million
    ) / Decimal("1000000")

    assert result.amount == expected
    assert result.currency == "USD"
    assert result.source == "deepseek"


def test_resolver_selects_claude_cost_source():
    resolver = create_multi_provider_resolver()

    context = BrainUsageContext(
        request_id="claude-resolver-test-001",
        user_id=1001,
        provider="anthropic",
        model="claude-opus-5-5",
        input_tokens=1000,
        output_tokens=500,
        cached_tokens=100,
    )

    result = resolver.resolve(context)

    expected = (
        Decimal("900") * Decimal("4")
        + Decimal("100") * Decimal("0.20")
        + Decimal("500") * Decimal("20")
    ) / Decimal("1000000")

    assert result.amount == expected
    assert result.currency == "USD"
    assert result.source == "anthropic"