from abc import ABC, abstractmethod

from brain.image_search.models import (
    ImageSearchRequest,
    ImageSearchResponse,
)


class ImageSearchService(ABC):
    """
    Provider-independent contract for image searching.

    Implementations may use Pixabay, Pexels, Brave,
    or other image search providers.
    """

    @abstractmethod
    def search(
        self,
        request: ImageSearchRequest,
    ) -> ImageSearchResponse:
        """
        Search for images matching the requested query.
        """
        raise NotImplementedError