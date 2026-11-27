from __future__ import annotations

import json
import os
from typing import Any, Iterator

from dotenv import load_dotenv
from openai import OpenAI

from brain.llm.llm_request_context import LLMRequestContext
from brain.llm.llm_service import LLMResponse, LLMService, LLMUsage


load_dotenv()


class OpenAIService(LLMService):
    """
    OpenAI Responses API implementation of the IRABRAIN LLMService contract.
    """

    def __init__(
        self,
        model: str = "gpt-5.5",
        api_key: str | None = None,
    ):
        self.model = model

        resolved_api_key = api_key or os.getenv("OPENAI_API_KEY")

        if not resolved_api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured.")

        self.client = OpenAI(
            api_key=resolved_api_key,
            timeout=90.0,
            max_retries=2,
        )

        self.last_stream_response: LLMResponse | None = None

    # =========================================================
    # NORMAL GENERATION
    # =========================================================

    def generate(
        self,
        prompt: str,
        *,
        request_context: LLMRequestContext | None = None,
        **kwargs: Any,
    ) -> LLMResponse:

        system_prompt = kwargs.pop("system_prompt", None)
        max_tokens = kwargs.pop("max_tokens", None)

        if max_tokens is not None:
            kwargs["max_output_tokens"] = max_tokens

        response = self.client.responses.create(
            model=self.model,
            instructions=system_prompt,
            input=prompt,
            **kwargs,
        )

        return LLMResponse(
            content=response.output_text or "",
            usage=self._extract_usage(response),
            provider="openai",
            model=self.model,
            metadata={
                "request_id": (
                    request_context.request_id
                    if request_context
                    else None
                ),
                "response_id": getattr(response, "id", None),
            },
        )

    # =========================================================
    # STREAMING GENERATION
    # =========================================================

    def generate_stream(
        self,
        prompt: str,
        *,
        request_context: LLMRequestContext | None = None,
        **kwargs: Any,
    ) -> Iterator[str]:

        self.last_stream_response = None

        system_prompt = kwargs.pop("system_prompt", None)
        max_tokens = kwargs.pop("max_tokens", None)

        if max_tokens is not None:
            kwargs["max_output_tokens"] = max_tokens

        stream = self.client.responses.create(
            model=self.model,
            instructions=system_prompt,
            input=prompt,
            stream=True,
            **kwargs,
        )

        full_content = ""
        final_response = None

        try:
            for event in stream:

                event_type = getattr(event, "type", None)

                if event_type == "response.output_text.delta":
                    delta = getattr(event, "delta", "")

                    if delta:
                        full_content += delta
                        yield delta

                elif event_type == "response.completed":
                    final_response = getattr(event, "response", None)

            self.last_stream_response = LLMResponse(
                content=full_content,
                usage=self._extract_usage(final_response),
                provider="openai",
                model=self.model,
                metadata={
                    "request_id": (
                        request_context.request_id
                        if request_context
                        else None
                    ),
                    "response_id": (
                        getattr(final_response, "id", None)
                        if final_response
                        else None
                    ),
                    "stream_interrupted": final_response is None,
                },
            )

        except Exception:
            self.last_stream_response = LLMResponse(
                content=full_content,
                usage=self._extract_usage(final_response),
                provider="openai",
                model=self.model,
                metadata={
                    "request_id": (
                        request_context.request_id
                        if request_context
                        else None
                    ),
                    "stream_interrupted": True,
                },
            )
            raise

        finally:
            close = getattr(stream, "close", None)
            if callable(close):
                close()

    # =========================================================
    # STRUCTURED GENERATION
    # =========================================================

    def _generate_structured_response(
        self,
        prompt: str,
        *,
        request_context: LLMRequestContext | None = None,
        system_prompt: str | None = None,
        temperature: float | None = None,
        **kwargs: Any,
    ) -> LLMResponse:

        instructions = system_prompt or "Return valid JSON only."

        if "JSON" not in instructions.upper():
            instructions += "\nReturn valid JSON only."

        max_tokens = kwargs.pop("max_tokens", None)

        if max_tokens is not None:
            kwargs["max_output_tokens"] = max_tokens

        if temperature is not None:
            kwargs["temperature"] = temperature

        response = self.client.responses.create(
            model=self.model,
            instructions=instructions,
            input=prompt,
            text={
                "format": {
                    "type": "json_object",
                }
            },
            **kwargs,
        )

        content = response.output_text or "{}"

        # Validate JSON before returning a successful response.
        json.loads(content)

        return LLMResponse(
            content=content,
            usage=self._extract_usage(response),
            provider="openai",
            model=self.model,
            metadata={
                "request_id": (
                    request_context.request_id
                    if request_context
                    else None
                ),
                "response_id": getattr(response, "id", None),
            },
        )

    def generate_structured(
        self,
        prompt: str,
        *,
        request_context: LLMRequestContext | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:

        response = self._generate_structured_response(
            prompt,
            request_context=request_context,
            system_prompt=kwargs.pop("system_prompt", None),
            temperature=kwargs.pop("temperature", None),
            **kwargs,
        )

        return json.loads(response.content)

    # =========================================================
    # USAGE EXTRACTION
    # =========================================================

    @staticmethod
    def _extract_usage(response: Any) -> LLMUsage | None:

        if response is None:
            return None

        usage = getattr(response, "usage", None)

        if usage is None:
            return None

        input_details = getattr(
            usage,
            "input_tokens_details",
            None,
        )

        output_details = getattr(
            usage,
            "output_tokens_details",
            None,
        )

        return LLMUsage(
            input_tokens=getattr(usage, "input_tokens", None),
            output_tokens=getattr(usage, "output_tokens", None),
            total_tokens=getattr(usage, "total_tokens", None),
            cached_tokens=(
                getattr(input_details, "cached_tokens", None)
                if input_details
                else None
            ),
            reasoning_tokens=(
                getattr(output_details, "reasoning_tokens", None)
                if output_details
                else None
            ),
        )
