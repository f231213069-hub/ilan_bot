import logging
from abc import ABC, abstractmethod
from datetime import date

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

from config import settings
from models import RawIlan

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """Tüm kaynak scraper'larının türetileceği temel sınıf."""

    source_name: str = ""
    base_url: str = ""

    def __init__(self) -> None:
        self.client = httpx.Client(
            timeout=settings.request_timeout_seconds,
            follow_redirects=True,
            headers={
                "User-Agent": settings.user_agent,
                "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8",
            },
        )

    def close(self) -> None:
        self.client.close()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        reraise=True,
    )
    def fetch_html(self, url: str) -> str:
        resp = self.client.get(url)
        resp.raise_for_status()
        return resp.text

    def fetch_soup(self, url: str) -> BeautifulSoup:
        return BeautifulSoup(self.fetch_html(url), "lxml")

    @abstractmethod
    def scrape(self, min_publish_date: date) -> list[RawIlan]:
        """min_publish_date ve sonrası ilanları çeker."""
        raise NotImplementedError
