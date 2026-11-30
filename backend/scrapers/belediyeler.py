import logging
from datetime import date
from urllib.parse import urljoin

from config import settings
from models import RawIlan
from processing.dedup import parse_turkish_date
from scrapers.base import BaseScraper
from scrapers.registry import register_scraper

logger = logging.getLogger(__name__)


@register_scraper
class BelediyelerScraper(BaseScraper):
    """Büyükşehir Kariyer Portalları: İBB (kariyer.ibb.istanbul) ve ABB (kariyer.ankara.bel.tr)."""

    source_name = "belediyeler"
    portals = [
        ("İstanbul Büyükşehir Belediyesi (İBB)", "https://kariyer.ibb.istanbul"),
        ("Ankara Büyükşehir Belediyesi (ABB)", "https://kariyer.ankara.bel.tr"),
    ]

    def scrape(self, min_publish_date: date) -> list[RawIlan]:
        results: list[RawIlan] = []
        seen_urls: set[str] = set()

        for institution, base_url in self.portals:
            try:
                soup = self.fetch_soup(base_url)
            except Exception as exc:
                logger.warning("[belediyeler] %s alınamadı: %s", base_url, exc)
                continue

            links = soup.select("a[href*='ilan'], a[href*='is-ilani'], .job-card a, .card a")
            for a_tag in links[: settings.max_pages_per_source * 15]:
                href = a_tag.get("href")
                if not href:
                    continue
                full_url = urljoin(base_url, href)
                if full_url in seen_urls or full_url.rstrip("/") == base_url.rstrip("/"):
                    continue
                seen_urls.add(full_url)

                title = a_tag.get_text(" ", strip=True)
                if len(title) < 6:
                    continue

                card_text = a_tag.parent.get_text(" | ", strip=True) if a_tag.parent else title
                pub_date = parse_turkish_date(card_text) or date.today()
                if pub_date < min_publish_date:
                    continue

                results.append(
                    RawIlan(
                        title=title[:300],
                        institution=institution,
                        source=self.source_name,
                        source_url=full_url,
                        publish_date=pub_date,
                        deadline=None,
                        raw_text=card_text,
                    )
                )

        logger.info("[belediyeler] %d belediye ilanı çekildi.", len(results))
        return results
