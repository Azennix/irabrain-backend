from brain.tools.base_tool import BaseTool
from brain.tools.tool_result import ToolResult
from brain.tools.tool_schema import ToolSchema

from brain.image_search.models import ImageSearchRequest
from brain.image_search.manager import ImageSearchManager
from brain.image_search.provider_factory import ImageSearchProviderFactory


class ImageSearchTool(BaseTool):

    def __init__(self):
        self.manager = ImageSearchManager(
            ImageSearchProviderFactory.create_providers()
        )

    @property
    def name(self) -> str:
        return "image_search"

    @property
    def description(self) -> str:
            return (
            "Finds real images from the web for any subject and shows them "
            "as downloadable cards. Use this whenever the user wants to see, "
            "get, or receive any image, photo, picture, or wallpaper of "
            "anything, however the request is worded, including requests "
            "Also use it when the user asks to be given or shown a "
            "concrete visible thing, such as an object, animal, food, "
            "or place, even without the word image. "
            "to generate or create an image (IRABRAIN does not generate "
            "images, so it searches instead). Do not use it when the user "
            "uploaded an image and is asking about that image."
        )

    @property
    def schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters={
                                "query": {
                    "type": "string",
                    "description": (
                        "Only the subject to search for, 1 to 5 words. "
                        "Remove words like generate, give, show, create, "
                        "image, photo, picture, please. "
                        "Example: 'generate a golden retriever puppy image' "
                        "becomes 'golden retriever puppy'."
                        
                    ),
                    "required": True,
                },
            },
        )

    def execute(
        self,
        query: str,
        count: int = 20,
    ) -> ToolResult:

        try:

            if not query or not query.strip():
                return ToolResult(
                    success=False,
                    error="Image search query cannot be empty.",
                )

            request = ImageSearchRequest(
                query=query.strip(),
                count=max(1, min(count, 30)),
                safe_search=True,
            )

            response = self.manager.search(request)

            if not response.success:
                return ToolResult(
                    success=False,
                    error=response.error or "Image search failed.",
                )

            output = {
                "query": response.query,
                "images": [
                    {
                        "title": image.title,
                        "image_url": image.image_url,
                        "thumbnail_url": image.thumbnail_url,
                        "source_url": image.source_url,
                        "source_name": image.source_name,
                        "width": image.width,
                        "height": image.height,
                        "provider": image.provider,
                    }
                    for image in response.images
                ],
                "total_results": response.total_results,
                "provider": response.provider,
                "metadata": response.metadata,
            }

            return ToolResult(
                success=True,
                output=output,
            )

        except Exception as exc:

            return ToolResult(
                success=False,
                error=str(exc),
            )