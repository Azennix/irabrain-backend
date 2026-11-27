from dotenv import load_dotenv

from brain.web_intelligence.web_search_tool import WebSearchTool


def main():

    load_dotenv()

    tool = WebSearchTool()

    result = tool.execute(
        query="latest cybersecurity news",
        count=5,
    )

    print("\n========== WEB SEARCH TOOL TEST ==========\n")
    print("Success:", result.success)

    if result.error:
        print("Error:", result.error)

    if result.success:
        print("Output:", result.output)


if __name__ == "__main__":
    main()