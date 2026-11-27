from brain.recharge.models import BrainUsageContext
from brain.recharge.settlement import BrainUsageSettlementService
from brain.recharge.calculator import BrainUnitCalculator

from brain.image_generation.models import (
    ImageGenerationRequest,
    ImageGenerationResult,
)


class ImageUsageToBrainUsageAdapter:
    """Converts successful image-generation usage into Brain Unit settlement."""

    def __init__(
        self,
        settlement_service: BrainUsageSettlementService,
        unit_calculator: BrainUnitCalculator,
    ):
        if settlement_service is None:
            raise ValueError("Settlement service is required.")

        if unit_calculator is None:
            raise ValueError("Brain Unit calculator is required.")

        self._settlement_service = settlement_service
        self._unit_calculator = unit_calculator

    def settle(
        self,
        request: ImageGenerationRequest,
        result: ImageGenerationResult,
    ):
        if request is None:
            raise ValueError("Image generation request is required.")

        if result is None:
            raise ValueError("Image generation result is required.")

        if not request.request_id:
            raise ValueError(
                "Request ID is required for Brain Unit settlement."
            )

        if not request.user_id:
            raise ValueError(
                "User ID is required for Brain Unit settlement."
            )

        usage = result.metadata.get("usage")

        if not isinstance(usage, dict):
            raise ValueError(
                "Image generation usage metadata is required."
            )

        context = BrainUsageContext(
            request_id=request.request_id,
            user_id=int(request.user_id),
            brain_tier=request.brain_tier,
            capability="IMAGE_GENERATION",
            task_type="image_generation",
            provider=result.provider,
            model=result.model,
            metadata={
                "source": "image_generation",
                "operation": "image_generation",
                "usage": usage,
            },
        )

        return self._settlement_service.settle(
            context=context,
            unit_calculator=self._unit_calculator,
        )