from brain.base.brain_request import BrainRequest
from brain.tools.tool_trigger_analyzer import ToolTriggerAnalyzer
from decision.intent_result import IntentResult, IntentType


analyzer = ToolTriggerAnalyzer()

test_queries = [
    "Search the web for latest AI news",
    "What is the latest cybersecurity news?",
    "What happened today?",
    "Hello bro",
    "Remember my startup idea",
    "What is 25 + 35?",
]

for query in test_queries:
    request = BrainRequest(query=query,user_id="test_user")

    intent = IntentResult(
        intent=IntentType.INFORMATION,
        confidence=0.95,
        requires_tool=False
    )

    decision = analyzer.analyze(request, intent)

    print(f"\nQuery: {query}")
    print(f"Use tools: {decision.should_use_tools}")
    print(f"Reason: {decision.reason}")