from __future__ import annotations

from decimal import Decimal

from brain.recharge.models import BrainUsageContext
from brain.recharge.cost.cost_result import ExecutionCost
from brain.recharge.cost.cost_source import ExecutionCostSource
from brain.recharge.config.pricing import GeminiImageModelPricing


class GeminiImageCostSource(ExecutionCostSource):
    """
    Resolves Gemini image-generation execution costs.

    Supports:
    - Text and image input tokens
    - Text output tokens
    - Thinking tokens
    - Image output tokens

    Provider pricing is separate from IRABrain Brain Unit pricing.
    """

    MILLION = Decimal("1000000")

    def __init__(
        self,
        model_pricing: dict[str, GeminiImageModelPricing],
        version: str,
    ):
        if not model_pricing:
            raise ValueError(
                "At least one Gemini image model price is required."
            )

        if not version or not version.strip():
            raise ValueError(
                "Gemini image pricing version is required."
            )

        self._model_pricing = dict(model_pricing)
        self._version = version

        for model, pricing in self._model_pricing.items():

            if not model.strip():
                raise ValueError(
                    "Model identifier cannot be empty."
                )

            for value in (
                pricing.input_cost_per_million,
                pricing.output_cost_per_million,
                pricing.image_output_cost_per_million,
            ):
                if value < 0:
                    raise ValueError(
                        f"Negative pricing is invalid for model {model}."
                    )

    @property
    def name(self) -> str:
        return "gemini_image"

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

        if (context.provider or "").lower() != "gemini":
            return None

        operation = context.metadata.get("operation")

        if operation != "image_generation":
            return None

        model = context.model

        if not model or model not in self._model_pricing:
            raise ValueError(
                f"No configured Gemini image pricing for model: {model}"
            )

        usage = context.metadata.get("usage")

        if not isinstance(usage, dict):
            raise ValueError(
                "Gemini image usage metadata is required."
            )

        pricing = self._model_pricing[model]

        text_input_tokens = usage.get(
            "text_input_tokens", 0
        )

        image_input_tokens = usage.get(
            "image_input_tokens", 0
        )

        text_output_tokens = usage.get(
            "text_output_tokens", 0
        )

        image_output_tokens = usage.get(
            "image_output_tokens", 0
        )

        thoughts_tokens = usage.get(
            "thoughts_tokens", 0
        )

        token_values = {
            "text_input_tokens": text_input_tokens,
            "image_input_tokens": image_input_tokens,
            "text_output_tokens": text_output_tokens,
            "image_output_tokens": image_output_tokens,
            "thoughts_tokens": thoughts_tokens,
        }

        for name, value in token_values.items():

            if (
                not isinstance(value, int)
                or isinstance(value, bool)
                or value < 0
            ):
                raise ValueError(
                    f"Invalid Gemini usage value: {name}"
                )

        total_input_tokens = (
            text_input_tokens + image_input_tokens
        )

        total_text_output_tokens = (
            text_output_tokens + thoughts_tokens
        )

        input_cost = (
            Decimal(total_input_tokens)
            * pricing.input_cost_per_million
            / self.MILLION
        )

        text_output_cost = (
            Decimal(total_text_output_tokens)
            * pricing.output_cost_per_million
            / self.MILLION
        )

        image_output_cost = (
            Decimal(image_output_tokens)
            * pricing.image_output_cost_per_million
            / self.MILLION
        )

        total_cost = (
            input_cost
            + text_output_cost
            + image_output_cost
        )

        return ExecutionCost(
            amount=total_cost,
            currency="USD",
            source=self.name,
            version=self.version,
            metadata={
                "provider": context.provider,
                "model": model,
                "operation": operation,
                "text_input_tokens": text_input_tokens,
                "image_input_tokens": image_input_tokens,
                "text_output_tokens": text_output_tokens,
                "thoughts_tokens": thoughts_tokens,
                "image_output_tokens": image_output_tokens,
                "input_cost": str(input_cost),
                "text_output_cost": str(text_output_cost),
                "image_output_cost": str(image_output_cost),
            },
        )