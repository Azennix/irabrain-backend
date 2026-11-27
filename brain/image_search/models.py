from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass(frozen=True)
class ImageSearchRequest:
    """Provider-independent request for image search."""

    query: str
    count: int = 20
    safe_search: bool = True
    request_id: Optional[str] = None


@dataclass
class ImageSearchResult:
    """Standardized image result from any search provider."""

    title: str

    image_url: str
    thumbnail_url: Optional[str]

    source_url: Optional[str]
    source_name: Optional[str]

    width: Optional[int] = None
    height: Optional[int] = None

    provider: Optional[str] = None

    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ImageSearchResponse:
    """Standardized response from the image search system."""

    query: str
    images: list[ImageSearchResult]

    success: bool
    provider: Optional[str] = None

    total_results: int = 0

    metadata: dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None