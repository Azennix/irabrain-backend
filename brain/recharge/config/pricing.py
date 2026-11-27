from dataclasses import dataclass
from decimal import Decimal



# =====================================================
# DEEPSEEK TECHNICAL COST CONFIGURATION
# =====================================================

@dataclass(frozen=True, slots=True)
class DeepSeekCostConfig:
    input_cost_per_million: Decimal
    output_cost_per_million: Decimal
    cached_input_cost_per_million: Decimal
    version: str = "deepseek-v4.1-flash-1"




# =====================================================
# OPENAI TECHNICAL COST CONFIGURATION
# =====================================================

@dataclass(frozen=True, slots=True)
class OpenAIModelPricing:
    input_cost_per_million: Decimal
    output_cost_per_million: Decimal
    cached_input_cost_per_million: Decimal
    version: str = "openai-pricing-v1"


@dataclass(frozen=True, slots=True)
class OpenAICostConfig:
    models: dict[str, OpenAIModelPricing]
    version: str = "openai-config-v1"


# =====================================================
# ANTHROPIC CLAUDE COST CONFIGURATION
# =====================================================

@dataclass(frozen=True, slots=True)
class ClaudeModelPricing:
    input_cost_per_million: Decimal
    output_cost_per_million: Decimal
    cached_input_cost_per_million: Decimal
    version: str = "claude-pricing-v1"


@dataclass(frozen=True, slots=True)
class ClaudeCostConfig:
    models: dict[str, ClaudeModelPricing]
    version: str = "claude-config-v1"


# =====================================================
# GEMINI IMAGE GENERATION COST CONFIGURATION
# =====================================================

@dataclass(frozen=True, slots=True)
class GeminiImageModelPricing:
    input_cost_per_million: Decimal
    output_cost_per_million: Decimal
    image_output_cost_per_million: Decimal


@dataclass(frozen=True, slots=True)
class GeminiImageCostConfig:
    models: dict[str, GeminiImageModelPricing]
    version: str = "gemini-image-pricing-v1"


# =====================================================
# BRAIN UNIT CONFIGURATION
# =====================================================

@dataclass(frozen=True, slots=True)
class BrainUnitConfig:
    unit_cost: Decimal
    currency: str = "INR"
    usd_to_inr_rate: Decimal = Decimal("90")
    version: str = "v2"


# =====================================================
# FREE BRAIN CONFIGURATION
# =====================================================

@dataclass(frozen=True, slots=True)
class FreeBrainConfig:
    allowance: Decimal
    reset_interval_hours: int
    version: str = "v1"


# =====================================================
# COMPLETE BRAIN RECHARGE CONFIGURATION
# =====================================================

@dataclass(frozen=True, slots=True)
class BrainRechargeConfig:
    deepseek: DeepSeekCostConfig
    brain_units: BrainUnitConfig
    free_brain: FreeBrainConfig
    openai: OpenAICostConfig | None = None
    claude: ClaudeCostConfig | None = None
    gemini_image: GeminiImageCostConfig | None = None


# =====================================================
# DEVELOPMENT CONFIGURATION
# =====================================================

DEV_BRAIN_RECHARGE_CONFIG = BrainRechargeConfig(

    deepseek=DeepSeekCostConfig(
        input_cost_per_million=Decimal("0.15"),
        output_cost_per_million=Decimal("0.60"),
        cached_input_cost_per_million=Decimal("0.003"),
    ),
    openai=OpenAICostConfig(
        models={
            "gpt-6-astra": OpenAIModelPricing(
                input_cost_per_million=Decimal("10"),
                output_cost_per_million=Decimal("50"),
                cached_input_cost_per_million=Decimal("1"),
            ),
        },
    ),
    claude=ClaudeCostConfig(
        models={
            "claude-opus-5-5": ClaudeModelPricing(
                input_cost_per_million=Decimal("4"),
                output_cost_per_million=Decimal("20"),
                cached_input_cost_per_million=Decimal("0.20"),
        ),
            "claude-sonnet-5-5": ClaudeModelPricing(
                input_cost_per_million=Decimal("2"),
                output_cost_per_million=Decimal("10"),
                cached_input_cost_per_million=Decimal("0.10"),
        ),
    },
),

    gemini_image=GeminiImageCostConfig(
        models={
            "gemini-3.1-flash-lite-image": GeminiImageModelPricing(
                input_cost_per_million=Decimal("0.25"),
                output_cost_per_million=Decimal("1.50"),
                image_output_cost_per_million=Decimal("30"),
        ),
            "gemini-3.1-flash-image": GeminiImageModelPricing(
                input_cost_per_million=Decimal("0.50"),
                output_cost_per_million=Decimal("3"),
                image_output_cost_per_million=Decimal("60"),
        ),
            "gemini-3-pro-image": GeminiImageModelPricing(
                input_cost_per_million=Decimal("2"),
                output_cost_per_million=Decimal("12"),
                image_output_cost_per_million=Decimal("120"),
        ),
    },
),




    brain_units=BrainUnitConfig(
        unit_cost=Decimal("0.01"),
        currency="INR",
        usd_to_inr_rate=Decimal("90"),
        version="v2",
),

    free_brain=FreeBrainConfig(
        allowance=Decimal("100"),
        reset_interval_hours=24,
    ),

    
)

