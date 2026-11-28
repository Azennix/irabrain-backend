from typing import Any
import time
from brain.memory.message_analysis_result import (
    MessageAnalysisResult,
    MessageType,
    ConversationScore,
)
from brain.semantic.semantic_analysis_result import (
    SemanticAnalysisResult,
)
from decision.intent_result import IntentType


class MessageAnalyzer:

    """
    Analyzes the user's message using ONE specialized LLM call.

    Responsibilities:

    1. Message classification
    2. Memory-pipeline decision
    3. LLM requirement decision
    4. Language classification
    5. Script detection
    6. Mixed-language detection
    7. Transliteration detection
    8. Tone detection
    9. Response-style detection
    10. Conversation relevance scoring

    This class DOES NOT:

    - generate the final response
    - execute tools
    - perform reasoning
    - retrieve memory
    - translate responses
    """

    def __init__(self, llm_service):

        self.llm_service = llm_service
        

    # =====================================================
    # MAIN ANALYSIS
    # =====================================================

    def analyze(
        self,
        request,
        conversation_history
    ) ->  SemanticAnalysisResult:

        analysis_started = time.perf_counter()

        current_message = (
            getattr(request, "query", None)
            or ""
        ).strip()
        fast_result = self._try_fast_path(current_message)

        if fast_result is not None:
            elapsed = time.perf_counter() - analysis_started
            print(
                  f"[LATENCY] MessageAnalyzer FAST PATH: "
                  f"{elapsed:.3f}s | Message: {current_message!r}"
    )
            return fast_result


        prompt = f"""
You are IRABRAIN's Semantic Message Analyzer.

Your responsibility is to understand the user's current message
using natural language understanding and relevant conversation context.

Do not use keyword matching as your primary reasoning method.
Interpret meaning, intent, context, language, and conversational behavior.

========================
CURRENT MESSAGE
========================
{current_message}

========================
CONVERSATION CONTEXT
========================
{conversation_history}

========================
ANALYSIS TASK
========================

Analyze the current message and produce an accurate semantic
classification.

1. MESSAGE TYPE
Classify the message as:
CHAT, QUESTION, COMMAND, MEMORY, TASK, or UNKNOWN.

Determine this from its meaning, not from individual keywords.

2. INTENT
Classify the primary intent as:
conversation, information, memory, memory_management,
comparison, decision, task, tool, or unknown.

Select the intent that best represents the user's actual purpose.

3. MEMORY PIPELINE
Determine whether the current message contains information
potentially valuable to IRABRAIN's memory system.

Consider relevant personal information, preferences, goals,
plans, interests, ongoing projects, experiences, and context.

Do not confuse asking about memory with providing information
that may be remembered.

Set should_enter_memory_pipeline accordingly.

Memory retrieval is handled by IRABRAIN's architecture and
is always enabled. Do not decide whether memory retrieval
should be disabled.

4. REASONING
Determine whether the message requires meaningful reasoning,
analysis, planning, evaluation, or problem-solving.

5. MEMORY
Determine whether the message requires memory-related
understanding, memory operations, or personal context.

6. TOOL REQUIREMENT
Determine whether fulfilling the message fundamentally
requires an external tool or capability.

Do not request tools for ordinary conversation or questions
that can be answered directly.

IRABRAIN cannot generate images in chat and cannot physically hand
anything over. Whenever the user wants to see, get, find, receive,
or have created ANY visual content (an image, photo, picture,
wallpaper, or similar) of a subject, in any language, phrasing, or
wording, and with or without the word "search" or "image", the
request requires the image_search tool.

If the user asks to be given, sent, or shown a concrete, visible
thing (an object, animal, food, place, person, vehicle, landmark)
such as "give me an apple" or "show a tiger", they mean pictures
of it. Treat it as an image request. Do not treat it as a joke or
casual chat.

Abstract things (advice, tips, ideas, explanations, help) are
not image requests.

Requests ABOUT an image the user uploaded, or conversations that
merely mention the word image in another sense, do not need it.
Decide from the user's actual meaning.

7. LANGUAGE
Identify the primary language used.

Supported language codes:
en, te, hi, ta, kn, ml, other

Identify the writing script:
latin, telugu, devanagari, tamil, kannada,
malayalam, other

Determine whether the message mixes languages.

If mixed, identify the secondary language when possible.

Determine whether the user is writing a language using
transliteration rather than its native script.

Understand natural multilingual communication, including
Telugu-English conversational writing.

8. TONE
Classify tone as:
casual, neutral, formal, or professional.

9. RESPONSE STYLE
Identify the most appropriate response style:
casual_tenglish, telugu, casual_english,
casual_mixed, formal_telugu,
professional_english, or standard.

Determine this from the user's communication style and
the message's context.

10. CONVERSATION RELEVANCE
Evaluate the relevance of each supplied conversation
message to the current message.

Score each item between 0.0 and 1.0.

Do not invent conversation IDs.

11. CONFIDENCE
Provide a confidence score between 0.0 and 1.0
representing your confidence in the overall analysis.

12. ENTITIES
Extract meaningful entities from the current message.

Do not invent entities or extract irrelevant words.

========================
CLASSIFICATION PRINCIPLES
========================

- Understand meaning rather than memorize phrases.
- Use conversation context when the current message
  depends on previous messages.
- Interpret short, casual, incomplete, and informal messages
  naturally.
- Understand multilingual and transliterated communication.
- Do not assume a message is a question merely because
  it contains a question mark.
- Do not assume a message is a command merely because
  it contains an imperative word.
- Distinguish conversational acknowledgements from actual
  decisions or actions using context.
- Avoid unnecessary memory pipeline activation.
- Avoid unnecessary tool requirements.
- Return accurate classifications rather than overthinking.
- Never fabricate information to fill missing context.

========================
OUTPUT REQUIREMENTS
========================

Return ONLY valid JSON.

{{
    "message_type": "CHAT",
    "intent": "conversation",
    "intent_confidence": 0.95,
    "entities": [],
    "requires_reasoning": false,
    "requires_memory": false,
    "requires_tool": false,
    "should_enter_memory_pipeline": false,
    "language": "en",
    "script": "latin",
    "is_mixed": false,
    "secondary_language": null,
    "is_transliterated": false,
    "tone": "casual",
    "response_style": "casual_english",
    "requires_llm": true,
    "confidence": 0.95,
    "conversation_scores": []
}}

Ensure all fields are present.

Use the actual message and context to determine values.
The JSON above is only a structural example.
"""

        

        result = self.llm_service.generate_structured(
            prompt=prompt,
            temperature=0.0
        )
        


        return self._normalize_result(
            result
        )


    # =====================================================
    # NORMALIZE RESULT
    # =====================================================

    def _normalize_result(
        self,
        result: dict[str, Any]
    ) ->  SemanticAnalysisResult:

        if not isinstance(result, dict):

            result = {}

        # =================================================
        # MESSAGE TYPE
        # =================================================

        message_type = self._normalize_message_type(
            result.get(
                "message_type",
                "UNKNOWN"
            )
        )



        # =================================================
        # CONVERSATION SCORES
        # =================================================

        conversation_scores = (
            self._normalize_conversation_scores(
                result.get(
                    "conversation_scores",
                    []
                )
            )
        )

        # =================================================
        # FINAL OBJECT
        # =================================================

        return SemanticAnalysisResult(
            message_type=message_type,

            intent=self._normalize_intent(
                result.get("intent", "unknown")
    ),

            intent_confidence=self._safe_float(
                result.get("intent_confidence", 0.0)
    ),

            entities=(
                result.get("entities", {})
                if isinstance(result.get("entities", {}), dict)
                else {}
    ),

            requires_reasoning=bool(
                result.get("requires_reasoning", False)
    ),

            requires_memory=bool(
                result.get("requires_memory", False)
    ),

            requires_tool=bool(
                result.get("requires_tool", False)
    ),

            should_enter_memory_pipeline=bool(
                result.get(
                    "should_enter_memory_pipeline",
                  False
        )
    ),

    # Always-on retrieval remains deterministic.
            requires_memory_retrieval=True,

            language=self._safe_string(
                result.get("language", "en"),
                "en"
            ).lower(),

            script=self._safe_string(
                result.get("script", "latin"),
               "latin"
               ).lower(),

            is_mixed=bool(
                result.get("is_mixed", False)
    ),

            secondary_language=(
                self._normalize_optional_language(
                    result.get("secondary_language")
        )
    ),

            is_transliterated=bool(
                result.get("is_transliterated", False)
    ),

            tone=self._safe_string(
                result.get("tone", "neutral"),
                "neutral"
            ).lower(),

            response_style=self._safe_string(
                result.get("response_style", "standard"),
                "standard"
            ).lower(),

            requires_llm=bool(
                result.get("requires_llm", True)
    ),

            confidence=self._safe_float(
                result.get("confidence", 0.7)
    ),

            conversation_scores=conversation_scores,
)
    @staticmethod
    def _normalize_intent(
    value
    ) -> IntentType:

        value = str(
            value or "unknown"
        ).strip().lower()

        allowed = {
        "conversation": IntentType.CONVERSATION,
        "information": IntentType.INFORMATION,
        "memory": IntentType.MEMORY,
        "memory_management": IntentType.MEMORY_MANAGEMENT,
        "comparison": IntentType.COMPARISON,
        "decision": IntentType.DECISION,
        "task": IntentType.TASK,
        "tool": IntentType.TOOL,
        "unknown": IntentType.UNKNOWN,
    }

        return allowed.get(
            value,
            IntentType.UNKNOWN
    )



    def to_message_analysis_result(
        self,
        result: SemanticAnalysisResult,
    ) -> MessageAnalysisResult:

        return MessageAnalysisResult(
            message_type=result.message_type,
            should_enter_memory_pipeline=(
                result.should_enter_memory_pipeline
        ),
            requires_memory_retrieval=(
                result.requires_memory_retrieval
        ),
            requires_llm=result.requires_llm,
            confidence=result.confidence,
            language=result.language,
            script=result.script,
            is_mixed=result.is_mixed,
            secondary_language=result.secondary_language,
            is_transliterated=result.is_transliterated,
            tone=result.tone,
            response_style=result.response_style,
            conversation_scores=result.conversation_scores,
    )


    def to_intent_result(
        self,
        result: SemanticAnalysisResult,
):
        from decision.intent_result import IntentResult

        return IntentResult(
            intent=result.intent,
            confidence=result.intent_confidence,
            entities=result.entities,
            requires_reasoning=result.requires_reasoning,
            requires_memory=result.requires_memory,
            requires_tool=result.requires_tool,
    )





















    # =====================================================
    # MESSAGE TYPE
    # =====================================================

    @staticmethod
    def _normalize_message_type(
        value
    ) -> MessageType:

        value = str(
            value or "UNKNOWN"
        ).strip().upper()

        allowed = {

            "CHAT": MessageType.CHAT,

            "QUESTION": MessageType.QUESTION,

            "COMMAND": MessageType.COMMAND,

            "MEMORY": MessageType.MEMORY,

            "TASK": MessageType.TASK,

            "UNKNOWN": MessageType.UNKNOWN,

            # Backward-compatible handling
            "GREETING": MessageType.CHAT,

            "OTHER": MessageType.UNKNOWN
        }

        return allowed.get(
            value,
            MessageType.UNKNOWN
        )

    # =====================================================
    # CONVERSATION SCORE NORMALIZATION
    # =====================================================

    @staticmethod
    def _normalize_conversation_scores(
        scores
    ) -> list[ConversationScore]:

        if not isinstance(
            scores,
            list
        ):

            return []

        normalized = []

        for item in scores:

            if not isinstance(
                item,
                dict
            ):

                continue

            message_id = item.get(
                "message_id"
            )

            if message_id is None:

                continue

            normalized.append(
                ConversationScore(

                    message_id=str(
                        message_id
                    ),

                    score=MessageAnalyzer._safe_float(
                        item.get(
                            "score",
                            0.0
                        )
                    ),

                    reasoning=str(
                        item.get(
                            "reasoning",
                            ""
                        )
                    )
                )
            )

        return normalized

    # =====================================================
    # STRING SAFETY
    # =====================================================

    @staticmethod
    def _safe_string(
        value,
        default: str
    ) -> str:

        if value is None:

            return default

        value = str(
            value
        ).strip()

        return value or default

    # =====================================================
    # FLOAT SAFETY
    # =====================================================

    @staticmethod
    def _safe_float(
        value
    ) -> float:

        try:

            value = float(
                value
            )

        except (
            TypeError,
            ValueError
        ):

            return 0.7

        return max(
            0.0,
            min(
                1.0,
                value
            )
        )

    # =====================================================
    # OPTIONAL LANGUAGE
    # =====================================================

    @staticmethod
    def _normalize_optional_language(
        value
    ):

        if value is None:

            return None

        value = str(
            value
        ).strip().lower()

        if not value:

            return None

        if value in {
            "none",
            "null",
            "unknown"
        }:

            return None

        return value

    def _try_fast_path(self, message: str):
        """
        IRABRAIN lightweight conversational classifier.

        Supports:
          - English
          - Telugu transliteration

        Only classifies explicitly recognized, simple messages.
         Ambiguous or unsupported messages return None and continue
        through the existing semantic LLM analyzer.

        Memory retrieval remains ALWAYS-ON.
        """

        import re

        from brain.memory.message_analysis_result import MessageType
        from brain.semantic.semantic_analysis_result import (
        SemanticAnalysisResult,
    )
        from decision.intent_result import IntentType

        if not isinstance(message, str) or not message.strip():
            return None

    # -------------------------------------------------
    # 1. NORMALIZE
    # -------------------------------------------------

        normalized = message.casefold().strip()

    # Normalize common apostrophe variants.
        normalized = (
            normalized
            .replace("’", "'")
            .replace("‘", "'")
            .replace("`", "'")
    )

    # Remove harmless punctuation while preserving words.
        normalized = re.sub(r"[^\w\s']", " ", normalized)
        normalized = re.sub(r"\s+", " ", normalized).strip()

    # Normalize common English contractions for matching.
        normalized = re.sub(r"\bwhat's\b", "what is", normalized)
        normalized = re.sub(r"\bhow's\b", "how is", normalized)
        normalized = re.sub(r"\bthat's\b", "that is", normalized)
        normalized = re.sub(r"\bit's\b", "it is", normalized)
        normalized = re.sub(r"\bthat's\b", "that is", normalized)

        if not normalized:
            return None

    # -------------------------------------------------
    # 2. PHRASE CATEGORIES
    #
    # Exact normalized matching only.
    # Do not classify arbitrary sentences by keywords.
    # -------------------------------------------------

        categories = {
            "greeting": {
            "en": {
                "hi",
                "hello",
                "hey",
                "hey there",
                "hi there",
                "hello there",
                "hi bro",
                "hello bro",
                "hey bro",
                "good morning",
                "good afternoon",
                "good evening",
                "morning",
                "afternoon",
                "evening",
                "how are you",
                "how are you doing",
                "how have you been",
                "what is up",
                "what is up bro",
                "how is it going",
            },
            "te": {
                "ela unnav",
                "ela unnav bro",
                "ela unnaru",
                "ela unnaru bro",
                "bagunnava",
                "bagunnava bro",
                "bagunnara",
                "namaskaram",
                "namaste",
                "em chestunnav",
                "em chestunnav bro",
            },
        },

        "farewell": {
            "en": {
                "bye",
                "goodbye",
                "bye bro",
                "see you",
                "see you later",
                "talk later",
                "catch you later",
                "take care",
                "good night",
                "have a good day",
            },
            "te": {
                "vellostha",
                "vellostha bro",
                "malli kaluddam",
                "tarvata matladadam",
                "bye bro vellostha",
            },
        },

        "gratitude": {
            "en": {
                "thanks",
                "thank you",
                "thanks bro",
                "thank you bro",
                "thank you so much",
                "thanks a lot",
                "many thanks",
                "really appreciate it",
            },
            "te": {
                "dhanyavadalu",
                "thanks bro",
                "chala thanks",
                "thank you bro",
            },
        },

        "apology": {
            "en": {
                "sorry",
                "sorry bro",
                "my bad",
                "i am sorry",
                "my mistake",
                "please forgive me",
            },
            "te": {
                "sorry bro",
                "kshaminchu",
                "nannu kshaminchu",
                "na tappu",
            },
        },

        "acknowledgement": {
            "en": {
                "got it",
                "understood",
                "i understand",
                "okay got it",
                "ok got it",
                "alright",
                "all right",
                "okay thanks",
                "ok thanks",
                "okay thank you",
                "ok thank you",
            },
            "te": {
                "ardham ayyindi",
                "ardhamayindi",
                "ardham ayyindi bro",
                "sare bro",
                "sare",
                "alage",
                "avunu",
            },
        },

        "celebration": {
            "en": {
                "awesome",
                "great",
                "nice",
                "excellent",
                "amazing",
                "fantastic",
                "wonderful",
                "perfect",
                "super",
                "super bro",
                "that is great",
                "that is awesome",
            },
            "te": {
                "super bro",
                "chala bagundi",
                "bagundi bro",
                "adbhutam",
                "chaala baagundi",
            },
        },

        "affirmation": {
            "en": {
                "yes",
                "yes bro",
                "sure",
                "sure bro",
                "absolutely",
                "definitely",
                "of course",
            },
            "te": {
                "avunu bro",
                "kachitanga",
                "tappakunda",
            },
        },

        "negative_acknowledgement": {
            "en": {
                "nope",
                "no",
                "no bro",
                "not really",
            },
            "te": {
                "ledu",
                "ledu bro",
                "vaddu",
            },
        },
    }

    # -------------------------------------------------
    # 3. FIND AN EXACT PHRASE MATCH
    # -------------------------------------------------

        matched_category = None
        matched_language = None

        for category, languages in categories.items():
            if normalized in languages["en"]:
                matched_category = category
                matched_language = "en"
                break

            if normalized in languages["te"]:
                matched_category = category
                matched_language = "te"
                break

    # Unknown or potentially context-dependent messages
    # continue through the existing semantic analyzer.
        if matched_category is None:
            return None

    # -------------------------------------------------
    # 4. CONSERVATIVE SAFETY CHECK
    #
    # Generic yes/no/okay responses can imply consent
    # or depend on previous conversational context.
    # Do not fast-path them initially.
    # -------------------------------------------------

        context_sensitive_categories = {
        "acknowledgement",
        "affirmation",
        "negative_acknowledgement",
    }

        if matched_category in context_sensitive_categories:
            return None

    # -------------------------------------------------
    # 5. BUILD A VALID SEMANTIC RESULT
    # -------------------------------------------------

        is_telugu_transliteration = matched_language == "te"

        if is_telugu_transliteration:
            response_style = "casual_tenglish"
            tone = "casual"
        else:
            response_style = (
                "casual_english"
                if any(word in normalized.split() for word in ("bro",))
                else "standard"
            )
            tone = "casual" if "bro" in normalized.split() else "neutral"

        return SemanticAnalysisResult(
            message_type=MessageType.CHAT,
            intent=IntentType.CONVERSATION,
            intent_confidence=0.99,
            entities={},
            requires_reasoning=False,
            requires_memory=False,
            requires_tool=False,
            should_enter_memory_pipeline=False,
            requires_memory_retrieval=True,
            language=matched_language,
            script="latin",
            is_mixed=False,
            secondary_language=None,
            is_transliterated=is_telugu_transliteration,
            tone=tone,
            response_style=response_style,
            requires_llm=True,
            confidence=0.99,
            conversation_scores=[],
    )
