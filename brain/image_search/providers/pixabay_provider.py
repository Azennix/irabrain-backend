import os
import httpx

from brain.image_search.models import (
    ImageSearchRequest,
    ImageSearchResponse,
    ImageSearchResult,
)
from brain.image_search.service import ImageSearchService


class PixabayImageProviderError(Exception):
    """Raised when Pixabay image search fails."""


class PixabayImageProvider(ImageSearchService):

    API_URL = "https://pixabay.com/api/"

    def __init__(
        self,
        api_key: str | None = None,
        client: httpx.Client | None = None,
    ):
        self.api_key = (
            api_key or os.getenv("PIXABAY_API_KEY")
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
                provider="pixabay",
                error="PIXABAY_API_KEY is not configured.",
            )

        count = max(1, min(request.count, 200))

        params = {
            "key": self.api_key,
            "q": request.query.strip(),
            "per_page": count,
            "safesearch": str(
                request.safe_search
            ).lower(),
        }

        try:
            response = self.client.get(
                self.API_URL,
                params=params,
            )

            response.raise_for_status()
            data = response.json()

        except httpx.HTTPError as exc:
            return ImageSearchResponse(
                query=request.query,
                images=[],
                success=False,
                provider="pixabay",
                error=f"Pixabay request failed: {str(exc)}",
            )

        except ValueError as exc:
            return ImageSearchResponse(
                query=request.query,
                images=[],
                success=False,
                provider="pixabay",
                error=f"Invalid Pixabay response: {str(exc)}",
            )

        images = []

        for item in data.get("hits", []):

            image_url = (
                item.get("largeImageURL")
                or item.get("webformatURL")
            )

            thumbnail_url = (
                item.get("previewURL")
                or item.get("webformatURL")
            )

            if not image_url:
                continue

            images.append(
                ImageSearchResult(
                    title=item.get("tags", ""),
                    image_url=image_url,
                    thumbnail_url=thumbnail_url,
                    source_url=item.get("pageURL"),
                    source_name="Pixabay",
                    width=item.get("imageWidth"),
                    height=item.get("imageHeight"),
                    provider="pixabay",
                    metadata={
                        "id": item.get("id"),
                        "tags": item.get("tags"),
                        "user": item.get("user"),
                        "user_id": item.get("user_id"),
                        "views": item.get("views"),
                        "downloads": item.get("downloads"),
                        "likes": item.get("likes"),
                    },
                )
            )

        return ImageSearchResponse(
            query=request.query,
            images=images,
            success=True,
            provider="pixabay",
            total_results=data.get(
                "totalHits",
                len(images),
            ),
            metadata={
                "request_id": request.request_id,
                "returned_results": len(images),
            },
        )