from typing import Type

from scrapers.base import BaseScraper

_REGISTRY: dict[str, Type[BaseScraper]] = {}


def register_scraper(cls: Type[BaseScraper]) -> Type[BaseScraper]:
    if not cls.source_name:
        raise ValueError(f"{cls.__name__} için source_name tanımlanmalı.")
    _REGISTRY[cls.source_name] = cls
    return cls


def get_scrapers(only: list[str] | None = None) -> list[BaseScraper]:
    # Eklentilerin import edilerek kayıt olmasını sağla
    import scrapers.belediyeler  # noqa: F401
    import scrapers.iskur_kurum_disi  # noqa: F401
    import scrapers.kamu_bankalari  # noqa: F401
    import scrapers.kamuilan_sbb  # noqa: F401
    import scrapers.kariyer_kapisi  # noqa: F401
    import scrapers.memurlar_net  # noqa: F401
    import scrapers.osym  # noqa: F401
    import scrapers.resmigazete  # noqa: F401
    import scrapers.tubitak_savunma  # noqa: F401
    import scrapers.yok_akademik  # noqa: F401

    if only:
        return [_REGISTRY[name]() for name in only if name in _REGISTRY]
    return [cls() for cls in _REGISTRY.values()]
