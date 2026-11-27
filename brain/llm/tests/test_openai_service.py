from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from brain.llm.openai_service import OpenAIService


@pytest.fixture
def service():
    return OpenAIService(model="test-model", api_key="test-key")


def make_usage():
    return SimpleNamespace(
        input_tokens=100,
        output_tokens=50,
        total_tokens=150,
        input_tokens_details=SimpleNamespace(cached_tokens=20),
        output_tokens_details=SimpleNamespace(reasoning_tokens=10),
    )


def make_response(content="Hello from OpenAI"):
    return SimpleNamespace(
        id="response_test_123",
        output_text=content,
        usage=make_usage(),
    )


def test_normal_generation(service):
    service.client.responses.create = Mock(return_value=make_response())

    result = service.generate("Hello")

    assert result.content == "Hello from OpenAI"
    assert result.provider == "openai"
    assert result.model == "test-model"
    assert result.usage.input_tokens == 100
    assert result.usage.output_tokens == 50


def test_streaming_generation(service):
    class MockStream:
        def __init__(self, events):
            self.events = events
            self.closed = False

        def __iter__(self):
            return iter(self.events)

        def close(self):
            self.closed = True

    events = [
        SimpleNamespace(type="response.output_text.delta", delta="Hello "),
        SimpleNamespace(type="response.output_text.delta", delta="world"),
        SimpleNamespace(
            type="response.completed",
            response=make_response("Hello world"),
        ),
    ]

    stream = MockStream(events)
    service.client.responses.create = Mock(return_value=stream)

    chunks = list(service.generate_stream("Hello"))

    assert "".join(chunks) == "Hello world"
    assert service.last_stream_response is not None
    assert service.last_stream_response.content == "Hello world"
    assert service.last_stream_response.usage.input_tokens == 100
    assert stream.closed is True


def test_structured_generation(service):
    service.client.responses.create = Mock(
        return_value=make_response('{"status": "success"}')
    )

    result = service.generate_structured("Return a JSON status")

    assert result == {"status": "success"}


def test_invalid_structured_json_raises(service):
    service.client.responses.create = Mock(
        return_value=make_response("not valid json")
    )

    with pytest.raises(ValueError):
        service.generate_structured("Return JSON")


def test_usage_extraction(service):
    usage = service._extract_usage(make_response())

    assert usage.input_tokens == 100
    assert usage.output_tokens == 50
    assert usage.total_tokens == 150
    assert usage.cached_tokens == 20
    assert usage.reasoning_tokens == 10


def test_missing_usage(service):
    response = SimpleNamespace(output_text="Hello", usage=None)

    assert service._extract_usage(response) is None
