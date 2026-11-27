import os

import httpx

from brain.web_intelligence.providers.base_search_provider import (
    BaseSearchProvider,
)
from brain.web_intelligence.models.web_search_result import (
    WebSearchResult,
)
from brain.web_intelligence.models.web_search_response import (
    WebSearchResponse,
)


class BraveSearchProvider(BaseSearchProvider):

    BASE_URL = "https://api.search.brave.com/res/v1/web/search"

    def __init__(self):

        self.api_key = os.getenv(
            "BRAVE_SEARCH_API_KEY"
        )

        self.timeout = 15.0

    def search(self, query: str, count: int = 10, **kwargs) -> WebSearchResponse:

        if not self.api_key:

            return WebSearchResponse(
                query=query,
                success=False,
                error="Brave Search API key is not configured.",
                provider="brave",
            )

        headers = {
            "Accept": "application/json",
            "X-Subscription-Token": self.api_key,
        }

        params = {
            "q": query,
            "count": count,
        }

        try:

            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(self.BASE_URL, headers=headers, params=params)

                response.raise_for_status()

                data = response.json()

            web_results = (
                data.get("web", {})
                .get("results", [])
            )

            results = []

            for item in web_results:

                results.append(
                    WebSearchResult(
                        title=item.get("title", ""),
                        url=item.get("url", ""),
                        description=item.get("description", ""),
                        source=item.get("profile", {}).get(
                            "name", ""
                        ),
                        published_date=item.get(
                            "age"
                        ),
                    )
                )

            return WebSearchResponse(
                query=query,
                results=results,
                provider="brave",
                total_results=len(results),
                success=True,
            )

        except httpx.TimeoutException:

            return WebSearchResponse(
                query=query,
                success=False,
                error="Brave Search request timed out.",
                provider="brave",
            )

        except httpx.HTTPStatusError as exc:

            return WebSearchResponse(
                query=query,
                success=False,
                error=f"Brave Search HTTP error: {exc.response.status_code}",
                provider="brave",
            )

        except Exception as exc:

            return WebSearchResponse(
                query=query,
                success=False,
                error=f"Brave Search failed: {str(exc)}",
                provider="brave",
            )