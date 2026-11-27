from brain.base.brain_request import BrainRequest
from brain.tools.tool_selector import ToolSelector
from brain.tools.tool_registry import ToolRegistry
from brain.web_intelligence.web_search_tool import WebSearchTool
from brain.tools.calculator_tool import CalculatorTool


class MockLLMService:
    def generate_structured(self, prompt, temperature=0.0):
        return {
            "requires_tool": False,
            "tool_name": None,
            "confidence": 0.0
        }


def main():
    registry = ToolRegistry()
    registry.register(WebSearchTool())
    registry.register(CalculatorTool())

    selector = ToolSelector(
        registry=registry,
        llm_service=MockLLMService()
    )

    test_queries = [
        "Search the web for latest AI news",
        "What is the latest cybersecurity news?",
        "Hello bro",
    ]

    for query in test_queries:
        request = BrainRequest(
            query=query,
            user_id="test_user"
        )

        decision = selector.select(request)

        print(f"\nQuery: {query}")
        print(f"Requires tool: {decision.requires_tool}")
        print(f"Selected tool: {decision.tool_name}")
        print(f"Confidence: {decision.confidence}")
        print(f"Reason: {decision.reason}")


if __name__ == "__main__":
    main()