from brain.image_search.models import (
    ImageSearchRequest,
    ImageSearchResponse,
    ImageSearchResult,
)


class ImageSearchManager:

    MINIMUM_RESULTS = 8

    def __init__(
        self,
        providers: list,
    ):
        self.providers = providers

    def search(
        self,
        request: ImageSearchRequest,
    ) -> ImageSearchResponse:

        all_images = []
        attempted_providers = []
        errors = []

        seen_urls = set()

        for provider in self.providers:

            provider_name = provider.__class__.__name__

            attempted_providers.append(
                provider_name
            )

            try:
                response = provider.search(request)

            except Exception as exc:
                errors.append(
                    f"{provider_name}: {str(exc)}"
                )
                continue

            if not response.success:
                errors.append(
                    response.error or
                    f"{provider_name} failed"
                )
                continue

            for image in response.images:

                image_url = (
                    image.image_url.strip()
                    if image.image_url
                    else ""
                )

                if not image_url:
                    continue

                if image_url in seen_urls:
                    continue

                seen_urls.add(image_url)
                all_images.append(image)

            # Stop when sufficient unique results are found.
            if len(all_images) >= self.MINIMUM_RESULTS:
                break

        return ImageSearchResponse(
            query=request.query,
            images=all_images,
            success=len(all_images) > 0,
            provider="fallback_chain",
            total_results=len(all_images),
            metadata={
                "attempted_providers": attempted_providers,
                "minimum_results": self.MINIMUM_RESULTS,
                "fallback_used": len(attempted_providers) > 1,
            },
            error=(
                "; ".join(errors)
                if errors and not all_images
                else None
            ),
        )