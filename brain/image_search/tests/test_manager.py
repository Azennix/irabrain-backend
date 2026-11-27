from brain.image_search.models import (
    ImageSearchRequest,
    ImageSearchResponse,
    ImageSearchResult,
)
from brain.image_search.manager import ImageSearchManager


class MockProvider:

    def __init__(self, name, images):
        self.name = name
        self.images = images
        self.called = False

    def search(self, request):
        self.called = True

        return ImageSearchResponse(
            query=request.query,
            images=self.images,
            success=True,
            provider=self.name,
            total_results=len(self.images),
        )


def create_images(count, start=0):

    return [
        ImageSearchResult(
            title=f"Image {i}",
            image_url=f"https://example.com/image{i}.jpg",
            thumbnail_url=f"https://example.com/thumb{i}.jpg",
            source_url=f"https://example.com/page{i}",
            source_name="Test Source",
            provider="test",
        )
        for i in range(start, start + count)
    ]


def test_manager_fallback_when_first_provider_has_insufficient_results():

    first = MockProvider("first", create_images(3))
    second = MockProvider("second", create_images(8, start=3))

    manager = ImageSearchManager([first, second])

    result = manager.search(
        ImageSearchRequest(query="nature")
    )

    assert first.called is True
    assert second.called is True
    assert result.success is True
    assert len(result.images) == 11


def test_manager_removes_duplicate_image_urls():

    first = MockProvider("first", create_images(5))
    second = MockProvider("second", create_images(5, start=3))

    manager = ImageSearchManager([first, second])

    result = manager.search(
        ImageSearchRequest(query="nature")
    )

    urls = [image.image_url for image in result.images]

    assert len(urls) == len(set(urls))
    assert len(result.images) == 8


def test_manager_stops_when_minimum_results_reached():

    first = MockProvider("first", create_images(8))
    second = MockProvider("second", create_images(10, start=8))

    manager = ImageSearchManager([first, second])

    result = manager.search(
        ImageSearchRequest(query="nature")
    )

    assert first.called is True
    assert second.called is False
    assert len(result.images) == 8