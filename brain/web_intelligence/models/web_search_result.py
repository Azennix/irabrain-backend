from dataclasses import dataclass


@dataclass(slots=True)
class WebSearchResult:

    title: str

    url: str

    description: str = ""

    source: str = ""

    published_date: str | None = None