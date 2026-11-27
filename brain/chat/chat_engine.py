from brain.engine.engine import Engine
from brain.llm.chat_prompt_builder import ChatPromptBuilder
from brain.chat.response_validator import ResponseValidator
from brain.chat.confidence_controller import ConfidenceController
from brain.llm.llm_request_context import LLMRequestContext
import time
class ChatEngine(Engine):

    def __init__(
        self,
        llm_service
    ):
        self.llm_service = llm_service

        self.response_validator = (
            ResponseValidator()
        )

        self.confidence_controller = (
            ConfidenceController()
        )

    # =====================================================
    # NORMAL RESPONSE
    # Existing pipeline
    # =====================================================

    def execute(
        self,
        request,
        context,
        conversation_history=None,
        reasoning_result=None,
        tool_result=None,
        language_policy=None
    ):

        prompt = ChatPromptBuilder.build(
            user_message=request.query,
            context=context,
            conversation_history=conversation_history,
            reasoning_result=reasoning_result,
            tool_result=tool_result,
            language_policy=language_policy,
            attachments=request.attachments,
            workspace_mode=request.metadata.get(
               "workspace_mode",
               "personal",
    ),
)

        llm_response = self.llm_service.generate(
             prompt
)

        response = llm_response.content

        response = (
            self.response_validator.validate(
                response
            )
        )

        confidence = 1.0

        if reasoning_result is not None:
            confidence = (
                reasoning_result.confidence
            )

        response = (
            self.confidence_controller.adjust(
                response=response,
                confidence=confidence
            )
        )

        print(
            "\n========== IRABRAIN =========="
        )

        print(response)

        print(
            "=============================="
        )

        return response

    # =====================================================
    # STREAMING RESPONSE
    # Final IRA answer only
    # =====================================================

    def execute_stream(
        self,
        request,
        context,
        conversation_history=None,
        reasoning_result=None,
        tool_result=None,
        language_policy=None,
        brain_tier=None,
        attachments=None,   
    ):

        stream_start = time.perf_counter()

        # =====================================================
        # 1. PROMPT BUILDING
        # =====================================================

        prompt_start = time.perf_counter()

        prompt = ChatPromptBuilder.build(
            user_message=request.query,
            context=context,
            conversation_history=conversation_history,
            reasoning_result=reasoning_result,
            tool_result=tool_result,
            language_policy=language_policy,
            attachments=attachments if attachments is not None else getattr(request, "attachments", None),
            workspace_mode=request.metadata.get(
                "workspace_mode",
                "personal",
            ),
        )

        prompt_end = time.perf_counter()

        print(
            f"[CHAT LATENCY] Prompt building: "
            f"{prompt_end - prompt_start:.3f}s"
        )

        # =====================================================
        # 2. REQUEST CONTEXT
        # =====================================================

        context_start = time.perf_counter()

        request_context = LLMRequestContext(
            request_id=request.request_id,
            user_id=request.user_id,
            brain_tier=brain_tier,
        )

        context_end = time.perf_counter()

        print(
            f"[CHAT LATENCY] Request context: "
            f"{context_end - context_start:.3f}s"
        )

        # =====================================================
        # 3. LLM STREAM INITIALIZATION + FIRST CHUNK
        # =====================================================

        full_response = ""

        llm_start = time.perf_counter()
        first_chunk_received = False

        for chunk in self.llm_service.generate_stream(
            prompt,
            request_context=request_context,
        ):

            if not first_chunk_received:

                first_chunk_received = True

                first_chunk_time = time.perf_counter()

                print(
                    f"[CHAT LATENCY] LLM first chunk: "
                    f"{first_chunk_time - llm_start:.3f}s"
                )

                print(
                    f"[CHAT LATENCY] ChatEngine first chunk total: "
                    f"{first_chunk_time - stream_start:.3f}s"
                )

            full_response += chunk

            yield chunk

        stream_end = time.perf_counter()

        print(
            f"[CHAT LATENCY] LLM stream duration: "
            f"{stream_end - llm_start:.3f}s"
        )

        print(
            f"[CHAT LATENCY] ChatEngine total: "
            f"{stream_end - stream_start:.3f}s"
        )

        # =====================================================
        # 4. VALIDATION
        # =====================================================

        validated_response = (
            self.response_validator.validate(
                full_response
            )
        )

        confidence = 1.0

        if reasoning_result is not None:
            confidence = reasoning_result.confidence

        final_response = (
            self.confidence_controller.adjust(
                response=validated_response,
                confidence=confidence,
            )
        )

        print(
            "\n========== IRABRAIN STREAM COMPLETE =========="
        )

        print(final_response)

        print(
            "=============================================="
        )