from abc import ABC, abstractmethod
from typing import Any

from brain.web_intelligence.models.web_search_response import (
    WebSearchResponse,
)


class BaseSearchProvider(ABC):

    """
    Base contract for all web search providers.
    """

    @abstractmethod
    async def search(
        self,
        query: str,
        **kwargs: Any
    ) -> WebSearchResponse:
        """
        Executes a search query and returns
        normalized search data.
        """
        pass