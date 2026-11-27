from brain.image_search.config import ImageSearchConfig

from brain.image_search.providers.pexels_provider import (
    PexelsImageProvider,
)

from brain.image_search.providers.pixabay_provider import (
    PixabayImageProvider,
)

from brain.image_search.providers.brave_image_provider import (
    BraveImageProvider,
)


class ImageSearchProviderFactory:

    @staticmethod
    def create_providers() -> list:

        providers = []

        # 1. Pexels - Primary (when configured)
        if ImageSearchConfig.PEXELS_API_KEY:
            providers.append(
                PexelsImageProvider(
                    api_key=ImageSearchConfig.PEXELS_API_KEY
                )
            )

        # 2. Pixabay - Secondary
        if ImageSearchConfig.PIXABAY_API_KEY:
            providers.append(
                PixabayImageProvider(
                    api_key=ImageSearchConfig.PIXABAY_API_KEY
                )
            )

        # 3. Brave - Final fallback
        if ImageSearchConfig.BRAVE_API_KEY:
            providers.append(
                BraveImageProvider(
                    api_key=ImageSearchConfig.BRAVE_API_KEY
                )
            )

        return providers