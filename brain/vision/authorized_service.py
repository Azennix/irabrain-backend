from brain.tier.capabilities import Capability
from brain.tier.capability_enforcer import CapabilityEnforcer
from brain.tier.models import BrainTier
from brain.vision.models import VisionRequest, VisionResult
from brain.vision.service import VisionUnderstandingService


class AuthorizedVisionService(VisionUnderstandingService):

    def __init__(self, provider: VisionUnderstandingService):
        self.provider = provider

    def understand(self, request: VisionRequest) -> VisionResult:
        try:
            tier = BrainTier(request.brain_tier.strip().upper())
        except (ValueError, AttributeError) as exc:
            raise PermissionError("Invalid Brain Tier.") from exc

        # Temporary: reuse an existing capability. Add a real
        # IMAGE_UNDERSTANDING capability later.
        CapabilityEnforcer.enforce(tier=tier, capability=Capability.BASIC_TOOLS)
        return self.provider.understand(request)