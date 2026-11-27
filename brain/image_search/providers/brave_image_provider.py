import os
import httpx

from brain.image_search.models import (
    ImageSearchRequest,
    ImageSearchResponse,
    ImageSearchResult,
)
from brain.image_search.service import ImageSearchService


class BraveImageProviderError(Exception):
    """Raised when Brave image search fails."""


class BraveImageProvider(ImageSearchService):

    API_URL = "https://api.search.brave.com/res/v1/images/search"

    def __init__(
        self,
        api_key: str | None = None,
        client: httpx.Client | None = None,
    ):
        self.api_key = (
            api_key or os.getenv("BRAVE_SEARCH_API_KEY")
        )

        self.client = client or httpx.Client(
            timeout=15.0
        )

    def search(
        self,
        request: ImageSearchRequest,
    ) -> ImageSearchResponse:

        if request is None:
            raise ValueError(
                "Image search request is required."
            )

        if not request.query or not request.query.strip():
            raise ValueError(
                "Image search query cannot be empty."
            )

        if not self.api_key:
            return ImageSearchResponse(
                query=request.query,
                images=[],
                success=False,
                provider="brave",
                error="BRAVE_SEARCH_API_KEY is not configured.",
            )

        count = max(1, min(request.count, 200))

        params = {
            "q": request.query.strip(),
            "count": count,
            "safesearch": (
                "strict" if request.safe_search else "off"
            ),
        }

        headers = {
            "Accept": "application/json",
            "X-Subscription-Token": self.api_key,
        }

        try:
            response = self.client.get(
                self.API_URL,
                params=params,
                headers=headers,
            )

            response.raise_for_status()
            data = response.json()

        except httpx.HTTPError as exc:
            return ImageSearchResponse(
                query=request.query,
                images=[],
                success=False,
                provider="brave",
                error=f"Brave image request failed: {str(exc)}",
            )

        except ValueError as exc:
            return ImageSearchResponse(
                query=request.query,
                images=[],
                success=False,
                provider="brave",
                error=f"Invalid Brave response: {str(exc)}",
            )

        images = []

        for item in data.get("results", []):

            properties = item.get("properties") or {}
            thumbnail = item.get("thumbnail") or {}

            image_url = (
                properties.get("url")
                or thumbnail.get("src")
            )

            thumbnail_url = (
                thumbnail.get("src")
                or properties.get("placeholder")
                or image_url
            )

            if not image_url:
                continue

            images.append(
                ImageSearchResult(
                    title=item.get("title") or "",
                image_url=image_url,
                thumbnail_url=thumbnail_url,
                source_url=item.get("url"),
                source_name=item.get("source"),
                width=(
                    properties.get("width")
                    or thumbnail.get("width")
                ),
                height=(
                    properties.get("height")
                    or thumbnail.get("height")
                ),
                provider="brave",
                metadata={
                    "page_fetched": item.get("page_fetched"),
                    "confidence": item.get("confidence"),
                    "placeholder": properties.get("placeholder"),
                    "meta_url": item.get("meta_url"),
                },
            )
        )

        return ImageSearchResponse(
            query=request.query,
            images=images,
            success=True,
            provider="brave",
            total_results=len(images),
            metadata={
                "request_id": request.request_id,
                "returned_results": len(images),
            },
        )