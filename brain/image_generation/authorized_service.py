from brain.image_generation.models import (
    ImageGenerationRequest,
    ImageGenerationResult,
)
from brain.image_generation.service import ImageGenerationService
from brain.tier.capabilities import Capability
from brain.tier.capability_enforcer import CapabilityEnforcer
from brain.tier.models import BrainTier


class AuthorizedImageGenerationService(ImageGenerationService):
    """Enforces Brain Tier authorization before image generation."""

    def __init__(self, provider: ImageGenerationService):
        self.provider = provider

    def generate(
        self,
        request: ImageGenerationRequest,
    ) -> ImageGenerationResult:

        try:
            tier = BrainTier(request.brain_tier.strip().upper())
        except (ValueError, AttributeError) as exc:
            raise PermissionError("Invalid Brain Tier.") from exc

        CapabilityEnforcer.enforce(
            tier=tier,
            capability=Capability.IMAGE_GENERATION,
        )

        return self.provider.generate(request)