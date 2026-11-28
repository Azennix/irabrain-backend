from brain.tier.capabilities import Capability
from brain.tier.capability_requirement import CapabilityRequirement


class CapabilityResolver:

    BASIC_TOOL_NAMES = {
        "calculator",
        "image_search",
    }

    ADVANCED_TOOL_NAMES = set()  # reserved for future advanced tools

    @staticmethod
    def resolve(
        analysis,
        intent,
        tool_name=None,
    ) -> CapabilityRequirement:

        if analysis is None:
            raise ValueError("Message analysis is required.")

        if intent is None:
            raise ValueError("Intent result is required.")

        # Tool-dependent requests
        if intent.requires_tool:

            # No tool was actually selected
            if not tool_name:
                return CapabilityRequirement(
                    capability=Capability.BASIC_CHAT,
                    confidence=intent.confidence,
                )

            # Basic tools
            if tool_name in CapabilityResolver.BASIC_TOOL_NAMES:
                return CapabilityRequirement(
                    capability=Capability.BASIC_TOOLS,
                    confidence=intent.confidence,
                )

            # Explicitly recognized advanced tools
                        # Web search has its own capability
            if tool_name == "web_search":
                return CapabilityRequirement(
                    capability=Capability.WEB_SEARCH,
                    confidence=intent.confidence,
                )

            # Explicitly recognized advanced tools
            if tool_name in CapabilityResolver.ADVANCED_TOOL_NAMES:
                return CapabilityRequirement(
                    capability=Capability.TOOLS,
                    confidence=intent.confidence,
            )

            # Unknown tools: default-deny
            raise ValueError(f"Unrecognized tool: {tool_name}")

        # Reasoning-dependent requests
        if intent.requires_reasoning:
            return CapabilityRequirement(
                capability=Capability.REASONING,
                confidence=intent.confidence,
            )

        # Memory-related requests
        if (
            intent.requires_memory
            or analysis.requires_memory_retrieval
        ):
            return CapabilityRequirement(
                capability=Capability.MEMORY,
                confidence=intent.confidence,
            )

        # Default conversational capability
        return CapabilityRequirement(
            capability=Capability.BASIC_CHAT,
            confidence=analysis.confidence,
        )