import pytest

from brain.image_search.models import ImageSearchRequest
from brain.image_search.providers.pexels_provider import (
    PexelsImageProvider,
)


class MockResponse:

    def __init__(self, data, status_code=200):
        self.data = data
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise Exception("HTTP Error")

    def json(self):
        return self.data


class MockClient:

    def __init__(self, response):
        self.response = response
        self.last_request = None

    def get(self, url, params=None, headers=None):
        self.last_request = {
            "url": url,
            "params": params,
            "headers": headers,
        }
        return self.response


def test_pexels_successful_search():

    mock_data = {
        "total_results": 1,
        "photos": [
            {
                "id": 123,
                "width": 1920,
                "height": 1080,
                "url": "https://www.pexels.com/photo/example/",
                "photographer": "Test Photographer",
                "photographer_url": "https://example.com",
                "photographer_id": 10,
                "alt": "Beautiful landscape",
                "src": {
                    "large": "https://images.example.com/large.jpg",
                    "medium": "https://images.example.com/medium.jpg",
                    "small": "https://images.example.com/small.jpg",
                    "tiny": "https://images.example.com/tiny.jpg",
                },
            }
        ],
    }

    mock_client = MockClient(MockResponse(mock_data))

    provider = PexelsImageProvider(
        api_key="test_key",
        client=mock_client,
    )

    request = ImageSearchRequest(
        query="beautiful landscape",
        count=10,
    )

    result = provider.search(request)

    assert result.success is True
    assert result.provider == "pexels"
    assert len(result.images) == 1

    image = result.images[0]

    assert image.provider == "pexels"
    assert image.image_url == "https://images.example.com/large.jpg"
    assert image.thumbnail_url == "https://images.example.com/medium.jpg"
    assert image.source_name == "Test Photographer"
    assert image.width == 1920
    assert image.height == 1080

    assert mock_client.last_request["params"]["query"] == "beautiful landscape"
    assert mock_client.last_request["params"]["per_page"] == 10
    assert mock_client.last_request["headers"]["Authorization"] == "test_key"


def test_pexels_missing_api_key():

    provider = PexelsImageProvider(
        api_key=None,
        client=MockClient(MockResponse({})),
    )

    provider.api_key = None

    request = ImageSearchRequest(query="nature")

    result = provider.search(request)

    assert result.success is False
    assert result.provider == "pexels"
    assert result.images == []
    assert "PEXELS_API_KEY" in result.error


def test_pexels_empty_results():

    mock_client = MockClient(
        MockResponse({
            "total_results": 0,
            "photos": [],
        })
    )

    provider = PexelsImageProvider(
        api_key="test_key",
        client=mock_client,
    )

    request = ImageSearchRequest(query="nothing")

    result = provider.search(request)

    assert result.success is True
    assert result.images == []
    assert result.total_results == 0