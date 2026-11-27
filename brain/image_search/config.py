import os


class ImageSearchConfig:

    MINIMUM_RESULTS = 8
    MAX_RESULTS = 30
    REQUEST_TIMEOUT = 15.0

    PIXABAY_API_KEY = os.getenv("PIXABAY_API_KEY")
    PEXELS_API_KEY = os.getenv("PEXELS_API_KEY")
    BRAVE_API_KEY = os.getenv("BRAVE_SEARCH_API_KEY")

    @classmethod
    def provider_status(cls) -> dict:
        return {
            "pixabay": bool(cls.PIXABAY_API_KEY),
            "pexels": bool(cls.PEXELS_API_KEY),
            "brave": bool(cls.BRAVE_API_KEY),
        }