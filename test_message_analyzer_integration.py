
from types import SimpleNamespace

from brain.memory.message_analyzer import MessageAnalyzer


class CountingLLM:
    def __init__(self):
        self.calls = 0

    def generate_structured(self, **kwargs):
        self.calls += 1

        return {
            "message_type": "QUESTION",
            "intent": "information",
            "intent_confidence": 0.95,
            "entities": {},
            "requires_reasoning": False,
            "requires_memory": False,
            "requires_tool": False,
            "should_enter_memory_pipeline": False,
            "requires_llm": True,
            "language": "en",
            "script": "latin",
            "is_mixed": False,
            "secondary_language": None,
            "is_transliterated": False,
            "tone": "neutral",
            "response_style": "standard",
            "confidence": 0.95,
            "conversation_scores": [],
        }


def main():
    llm = CountingLLM()
    analyzer = MessageAnalyzer(llm)

    print("\nIRABRAIN ANALYZER INTEGRATION TEST")
    print("=" * 60)

    # Test 1: Simple greeting should bypass the analysis LLM.
    request = SimpleNamespace(query="Hi bro")

    result = analyzer.analyze(
        request=request,
        conversation_history=[],
    )

    assert llm.calls == 0, (
        "Greeting unexpectedly invoked the analysis LLM"
    )
    assert result.requires_memory_retrieval is True

    print("PASS | Greeting bypasses preliminary LLM call")

    # Test 2: Complex/unrecognized input should use full analysis.
    request = SimpleNamespace(
        query="Explain how database indexing works"
    )

    result = analyzer.analyze(
        request=request,
        conversation_history=[],
    )

    assert llm.calls == 1, (
        "Full-analysis fallback did not call the LLM"
    )
    assert result.requires_memory_retrieval is True

    print("PASS | Unrecognized message uses existing analyzer")
    print("PASS | Always-on retrieval flag preserved")

    print("=" * 60)
    print("All integration checks passed.")


if __name__ == "__main__":
    main()

