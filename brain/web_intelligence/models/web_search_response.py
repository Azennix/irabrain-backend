from dataclasses import dataclass, field

from brain.web_intelligence.models.web_search_result import WebSearchResult


@dataclass(slots=True)
class WebSearchResponse:

    query: str

    results: list[WebSearchResult] = field(
        default_factory=list
    )

    provider: str = ""

    total_results: int | None = None

    success: bool = True

    error: str | None = None