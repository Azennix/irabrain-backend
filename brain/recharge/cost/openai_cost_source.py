from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from brain.recharge.models import BrainUsageContext
from brain.recharge.cost.cost_result import ExecutionCost
from brain.recharge.cost.cost_source import ExecutionCostSource
from brain.recharge.config.pricing import OpenAIModelPricing



class OpenAICostSource(ExecutionCostSource):
    """
    Resolves OpenAI technical execution costs.

    Model prices are injected through configuration.
    Product Brain pricing and settlement remain separate.
    """

    def __init__(
        self,
        model_pricing: dict[str, OpenAIModelPricing],
        version: str,
    ):
        if not model_pricing:
            raise ValueError(
                "At least one OpenAI model price is required."
            )

        self._model_pricing = dict(model_pricing)
        self._version = version

        for model, pricing in self._model_pricing.items():
            if not model.strip():
                raise ValueError("Model identifier cannot be empty.")

            for value in (
                pricing.input_cost_per_million,
                pricing.output_cost_per_million,
                pricing.cached_input_cost_per_million,
            ):
                if value < 0:
                    raise ValueError(
                        f"Negative pricing is invalid for model {model}."
                    )

    @property
    def name(self) -> str:
        return "openai"

    @property
    def version(self) -> str:
        return self._version

    def resolve(
        self,
        context: BrainUsageContext,
    ) -> ExecutionCost | None:

        if context is None:
            raise ValueError(
                "Brain usage context is required."
            )

        if (context.provider or "").lower() != "openai":
            return None

        model = context.model

        if not model or model not in self._model_pricing:
            raise ValueError(
                f"No configured OpenAI pricing for model: {model}"
            )

        pricing = self._model_pricing[model]

        input_tokens = context.input_tokens or 0
        output_tokens = context.output_tokens or 0
        cached_tokens = context.cached_tokens or 0

        if input_tokens < 0 or output_tokens < 0 or cached_tokens < 0:
            raise ValueError(
                "Token counts cannot be negative."
            )

        if cached_tokens > input_tokens:
            raise ValueError(
                "Cached tokens cannot exceed total input tokens."
            )

        regular_input_tokens = input_tokens - cached_tokens

        input_cost = (
            Decimal(regular_input_tokens)
            * pricing.input_cost_per_million
            / Decimal("1000000")
        )

        cached_cost = (
            Decimal(cached_tokens)
            * pricing.cached_input_cost_per_million
            / Decimal("1000000")
        )

        output_cost = (
            Decimal(output_tokens)
            * pricing.output_cost_per_million
            / Decimal("1000000")
        )

        total_cost = input_cost + cached_cost + output_cost

        return ExecutionCost(
            amount=total_cost,
            currency="USD",
            source=self.name,
            version=self.version,
            metadata={
                "provider": context.provider,
                "model": model,
                "input_tokens": input_tokens,
                "regular_input_tokens": regular_input_tokens,
                "cached_tokens": cached_tokens,
                "output_tokens": output_tokens,
                "reasoning_tokens": context.reasoning_tokens or 0,
                "reasoning_included_in_output": True,
            },
        )
