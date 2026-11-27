from decimal import Decimal

from brain.recharge.config import DEV_BRAIN_RECHARGE_CONFIG
from brain.recharge.cost.claude_cost_source import ClaudeCostSource
from brain.recharge.models import BrainUsageContext


def test_claude_opus_cost_calculation():
    config = DEV_BRAIN_RECHARGE_CONFIG.claude

    source = ClaudeCostSource(
        model_pricing=config.models,
        version=config.version,
    )

    context = BrainUsageContext(
        request_id="claude-cost-test-001",
        user_id=1001,
        provider="anthropic",
        model="claude-opus-5-5",
        input_tokens=1000,
        output_tokens=500,
        cached_tokens=100,
    )

    result = source.resolve(context)

    expected = (
        Decimal("900") * Decimal("4")
        + Decimal("100") * Decimal("0.20")
        + Decimal("500") * Decimal("20")
    ) / Decimal("1000000")

    assert result.amount == expected
    assert result.currency == "USD"
    assert result.source == "anthropic"