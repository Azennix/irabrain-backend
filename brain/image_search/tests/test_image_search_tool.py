from brain.image_search.image_search_tool import ImageSearchTool
from brain.image_search.models import (
    ImageSearchResponse,
    ImageSearchResult,
)


class MockManager:

    def __init__(self, response):
        self.response = response
        self.last_request = None

    def search(self, request):
        self.last_request = request
        return self.response


def test_image_search_tool_success():

    images = [
        ImageSearchResult(
            title="Mountain",
            image_url="https://example.com/mountain.jpg",
            thumbnail_url="https://example.com/thumb.jpg",
            source_url="https://example.com/page",
            source_name="Test Source",
            provider="pixabay",
        )
    ]

    mock_manager = MockManager(
        ImageSearchResponse(
            query="mountains",
            images=images,
            success=True,
            provider="fallback_chain",
            total_results=1,
        )
    )

    tool = ImageSearchTool()
    tool.manager = mock_manager

    result = tool.execute(
        query="mountains",
        count=5,
    )

    assert result.success is True
    assert result.output["query"] == "mountains"
    assert len(result.output["images"]) == 1
    assert result.output["images"][0]["image_url"] == "https://example.com/mountain.jpg"
    assert mock_manager.last_request.count == 5


def test_image_search_tool_empty_query():

    tool = ImageSearchTool()

    result = tool.execute(query="")

    assert result.success is False
    assert "cannot be empty" in result.error


def test_image_search_tool_provider_failure():

    mock_manager = MockManager(
        ImageSearchResponse(
            query="mountains",
            images=[],
            success=False,
            provider="fallback_chain",
            error="All providers failed.",
        )
    )

    tool = ImageSearchTool()
    tool.manager = mock_manager

    result = tool.execute(query="mountains")

    assert result.success is False
    assert result.error == "All providers failed."