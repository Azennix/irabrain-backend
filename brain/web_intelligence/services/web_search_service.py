from brain.web_intelligence.providers.base_search_provider import (
    BaseSearchProvider,
)
from brain.web_intelligence.providers.brave_search_provider import (
    BraveSearchProvider,
)
from brain.web_intelligence.models.web_search_response import (
    WebSearchResponse,
)


class WebSearchService:

    """
    Provider-independent web search orchestration.
    """

    def __init__(
        self,
        provider: BaseSearchProvider | None = None,
    ):

        self.provider = (
            provider
            or BraveSearchProvider()
        )

    def search(self, query: str, count: int = 10) -> WebSearchResponse:

        if not query or not query.strip():

            return WebSearchResponse(
                query=query,
                success=False,
                error="Search query cannot be empty.",
                provider="",
            )

        count = max(
            1,
            min(count, 20)
        )

        return self.provider.search(
            query=query.strip(),
            count=count,
        )