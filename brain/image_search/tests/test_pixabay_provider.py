import pytest

from brain.image_search.models import ImageSearchRequest
from brain.image_search.providers.pixabay_provider import (
    PixabayImageProvider,
)


class MockResponse:

    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self.data


class MockClient:

    def __init__(self, response):
        self.response = response
        self.last_request = None

    def get(self, url, params):
        self.last_request = {
            "url": url,
            "params": params,
        }
        return self.response


def test_pixabay_successful_search():

    mock_data = {
        "total": 1,
        "totalHits": 1,
        "hits": [
            {
                "id": 123,
                "tags": "mountains, nature",
                "largeImageURL": "https://example.com/image.jpg",
                "webformatURL": "https://example.com/web.jpg",
                "previewURL": "https://example.com/preview.jpg",
                "pageURL": "https://pixabay.com/photos/example/",
                "imageWidth": 1920,
                "imageHeight": 1080,
                "user": "test_user",
                "user_id": 456,
                "views": 1000,
                "downloads": 200,
                "likes": 50,
            }
        ],
    }

    mock_client = MockClient(
        MockResponse(mock_data)
    )

    provider = PixabayImageProvider(
        api_key="test_key",
        client=mock_client,
    )

    request = ImageSearchRequest(
        query="mountains",
        count=10,
    )

    result = provider.search(request)

    assert result.success is True
    assert result.provider == "pixabay"
    assert len(result.images) == 1

    image = result.images[0]

    assert image.title == "mountains, nature"
    assert image.image_url == "https://example.com/image.jpg"
    assert image.thumbnail_url == "https://example.com/preview.jpg"
    assert image.source_name == "Pixabay"
    assert image.width == 1920
    assert image.height == 1080

    assert mock_client.last_request["params"]["q"] == "mountains"
    assert mock_client.last_request["params"]["per_page"] == 10


def test_pixabay_missing_api_key():

    provider = PixabayImageProvider(
        api_key="",
        client=MockClient(
            MockResponse({})
        ),
    )

    request = ImageSearchRequest(
        query="mountains"
    )

    result = provider.search(request)

    assert result.success is False
    assert result.provider == "pixabay"
    assert "PIXABAY_API_KEY" in result.error


def test_pixabay_empty_results():

    mock_client = MockClient(
        MockResponse(
            {
                "total": 0,
                "totalHits": 0,
                "hits": [],
            }
        )
    )

    provider = PixabayImageProvider(
        api_key="test_key",
        client=mock_client,
    )

    result = provider.search(
        ImageSearchRequest(
            query="nonexistent-image-query",
        )
    )

    assert result.success is True
    assert result.images == []
    assert result.total_results == 0