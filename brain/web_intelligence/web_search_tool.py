from brain.tools.base_tool import BaseTool
from brain.tools.tool_result import ToolResult
from brain.tools.tool_schema import ToolSchema

from brain.web_intelligence.services.web_search_service import (
    WebSearchService,
)


class WebSearchTool(BaseTool):

    def __init__(
        self,
        search_service: WebSearchService | None = None,
    ):
        self.search_service = (
            search_service
            or WebSearchService()
        )

    @property
    def name(self) -> str:
        return "web_search"

    @property
    def description(self) -> str:
        return (
            "Searches the live internet for current information, "
            "news, websites, research, facts, and recent developments. "
            "Use this tool when the user requests live information "
            "or explicitly asks to search the web."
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
                        "The search query to find relevant "
                        "information on the internet."
                    ),
                    "required": True,
                },
                "count": {
                    "type": "integer",
                    "description": (
                        "Number of search results to retrieve "
                        "(between 1 and 20)."
                    ),
                    "required": False,
                },
            },
        )

    def execute(self, query: str, count: int = 10) -> ToolResult:

        try:

            response = self.search_service.search(
                query=query,
                count=count,
            )

            if not response.success:

                return ToolResult(
                    success=False,
                    error=response.error,
                )

            output = {
                "query": response.query,
                "provider": response.provider,
                "total_results": response.total_results,
                "results": [
                    {
                        "title": result.title,
                        "url": result.url,
                        "description": result.description,
                        "source": result.source,
                        "published_date": result.published_date,
                    }
                    for result in response.results
                ],
            }

            return ToolResult(
                success=True,
                output=output,
            )

        except Exception as exc:

            return ToolResult(
                success=False,
                error=f"Web search tool failed: {str(exc)}",
            )