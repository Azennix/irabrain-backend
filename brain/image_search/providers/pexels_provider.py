import os
import httpx

from brain.image_search.models import (
    ImageSearchRequest,
    ImageSearchResponse,
    ImageSearchResult,
)
from brain.image_search.service import ImageSearchService


class PexelsImageProviderError(Exception):
    """Raised when Pexels image search fails."""


class PexelsImageProvider(ImageSearchService):

    API_URL = "https://api.pexels.com/v1/search"

    def __init__(
        self,
        api_key: str | None = None,
        client: httpx.Client | None = None,
    ):
        self.api_key = (
            api_key or os.getenv("PEXELS_API_KEY")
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
                provider="pexels",
                error="PEXELS_API_KEY is not configured.",
            )

        count = max(1, min(request.count, 80))

        params = {
            "query": request.query.strip(),
            "per_page": count,
        }

        headers = {
            "Authorization": self.api_key,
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
                provider="pexels",
                error=f"Pexels request failed: {str(exc)}",
            )

        except ValueError as exc:
            return ImageSearchResponse(
                query=request.query,
                images=[],
                success=False,
                provider="pexels",
                error=f"Invalid Pexels response: {str(exc)}",
            )

        images = []

        for item in data.get("photos", []):

            src = item.get("src", {})

            image_url = (
                src.get("large")
                or src.get("original")
                or src.get("medium")
            )

            thumbnail_url = (
                src.get("medium")
                or src.get("small")
                or src.get("tiny")
            )

            if not image_url:
                continue

            photographer = item.get("photographer")

            images.append(
                ImageSearchResult(
                    title=item.get("alt", ""),
                    image_url=image_url,
                    thumbnail_url=thumbnail_url,
                    source_url=item.get("url"),
                    source_name=photographer or "Pexels",
                    width=item.get("width"),
                    height=item.get("height"),
                    provider="pexels",
                    metadata={
                        "id": item.get("id"),
                        "photographer": photographer,
                        "photographer_url": item.get(
                            "photographer_url"
                        ),
                        "photographer_id": item.get(
                            "photographer_id"
                        ),
                        "alt": item.get("alt"),
                    },
                )
            )

        return ImageSearchResponse(
            query=request.query,
            images=images,
            success=True,
            provider="pexels",
            total_results=data.get(
                "total_results",
                len(images),
            ),
            metadata={
                "request_id": request.request_id,
                "returned_results": len(images),
            },
        )