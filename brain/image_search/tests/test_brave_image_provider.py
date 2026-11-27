from brain.image_search.models import ImageSearchRequest
from brain.image_search.providers.brave_image_provider import BraveImageProvider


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


def test_brave_image_successful_search():

    mock_data = {
        "results": [
            {
                "title": "Mountain landscape",
                "url": "https://example.com/mountain",
                "source": "Example Source",
                "page_fetched": "2026-01-01",
                "confidence": 0.95,
                "properties": {
                    "url": "https://images.example.com/mountain.jpg",
                    "width": 1920,
                    "height": 1080,
                },
                "thumbnail": {
                    "src": "https://images.example.com/thumb.jpg",
                    "width": 400,
                    "height": 300,
                },
            }
        ]
    }

    mock_client = MockClient(MockResponse(mock_data))

    provider = BraveImageProvider(
        api_key="test_key",
        client=mock_client,
    )

    request = ImageSearchRequest(
        query="mountain landscape",
        count=10,
        safe_search=True,
    )

    result = provider.search(request)

    assert result.success is True
    assert result.provider == "brave"
    assert len(result.images) == 1

    image = result.images[0]

    assert image.image_url == "https://images.example.com/mountain.jpg"
    assert image.thumbnail_url == "https://images.example.com/thumb.jpg"
    assert image.source_url == "https://example.com/mountain"
    assert image.width == 1920
    assert image.height == 1080
    assert image.provider == "brave"

    assert mock_client.last_request["params"]["q"] == "mountain landscape"
    assert mock_client.last_request["params"]["count"] == 10
    assert mock_client.last_request["params"]["safesearch"] == "strict"
    assert mock_client.last_request["headers"]["X-Subscription-Token"] == "test_key"


def test_brave_missing_api_key():

    provider = BraveImageProvider(
        api_key=None,
        client=MockClient(MockResponse({})),
    )

    provider.api_key = None

    result = provider.search(
        ImageSearchRequest(query="nature")
    )

    assert result.success is False
    assert result.provider == "brave"
    assert result.images == []
    assert "BRAVE_SEARCH_API_KEY" in result.error


def test_brave_empty_results():

    mock_client = MockClient(
        MockResponse({"results": []})
    )

    provider = BraveImageProvider(
        api_key="test_key",
        client=mock_client,
    )

    result = provider.search(
        ImageSearchRequest(query="nothing")
    )

    assert result.success is True
    assert result.images == []