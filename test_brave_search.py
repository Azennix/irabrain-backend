from dotenv import load_dotenv

from brain.web_intelligence.providers.brave_search_provider import (
    BraveSearchProvider,
)


def main():

    load_dotenv()

    provider = BraveSearchProvider()

    result = provider.search(
        query="latest artificial intelligence news",
        count=5,
    )

    print("\n========== BRAVE SEARCH TEST ==========\n")
    print("Success:", result.success)
    print("Provider:", result.provider)
    print("Query:", result.query)
    print("Total results:", result.total_results)

    if result.error:
        print("Error:", result.error)

    for index, item in enumerate(result.results, start=1):

        print(f"\n--- Result {index} ---")
        print("Title:", item.title)
        print("URL:", item.url)
        print("Description:", item.description)
        print("Source:", item.source)


if __name__ == "__main__":
    main()