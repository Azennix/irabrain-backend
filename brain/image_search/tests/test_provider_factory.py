from brain.image_search.provider_factory import ImageSearchProviderFactory
from brain.image_search.providers.pexels_provider import PexelsImageProvider
from brain.image_search.providers.pixabay_provider import PixabayImageProvider
from brain.image_search.providers.brave_image_provider import BraveImageProvider


def test_factory_returns_providers_in_priority_order(monkeypatch):

    monkeypatch.setattr(
        "brain.image_search.provider_factory.ImageSearchConfig.PEXELS_API_KEY",
        "pexels_test_key",
    )

    monkeypatch.setattr(
        "brain.image_search.provider_factory.ImageSearchConfig.PIXABAY_API_KEY",
        "pixabay_test_key",
    )

    monkeypatch.setattr(
        "brain.image_search.provider_factory.ImageSearchConfig.BRAVE_API_KEY",
        "brave_test_key",
    )

    providers = ImageSearchProviderFactory.create_providers()

    assert len(providers) == 3

    assert isinstance(providers[0], PexelsImageProvider)
    assert isinstance(providers[1], PixabayImageProvider)
    assert isinstance(providers[2], BraveImageProvider)


def test_factory_skips_unconfigured_providers(monkeypatch):

    monkeypatch.setattr(
        "brain.image_search.provider_factory.ImageSearchConfig.PEXELS_API_KEY",
        None,
    )

    monkeypatch.setattr(
        "brain.image_search.provider_factory.ImageSearchConfig.PIXABAY_API_KEY",
        "pixabay_test_key",
    )

    monkeypatch.setattr(
        "brain.image_search.provider_factory.ImageSearchConfig.BRAVE_API_KEY",
        None,
    )

    providers = ImageSearchProviderFactory.create_providers()

    assert len(providers) == 1
    assert isinstance(providers[0], PixabayImageProvider)