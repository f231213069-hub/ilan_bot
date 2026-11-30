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
class IskurKurumDisiScraper(BaseScraper):
    """İŞKUR Kurum Dışı Kamu İşçi Alımı İlanları (PDF/liste bazlı)."""

    source_name = "iskur_kurum_disi"
    base_url = "https://www.iskur.gov.tr"
    list_path = "/baglantilar/kurum-disi-kamu-isci-alimi-ilanlari/"

    def scrape(self, min_publish_date: date) -> list[RawIlan]:
        results: list[RawIlan] = []
        seen_urls: set[str] = set()

        try:
            soup = self.fetch_soup(urljoin(self.base_url, self.list_path))
        except Exception as exc:
            logger.error("[iskur_kurum_disi] Sayfa alınamadı: %s", exc)
            return results

        rows = soup.select("table tbody tr, a[href$='.pdf']")
        for el in rows[: settings.max_pages_per_source * 25]:
            a_tag = el if el.name == "a" else el.select_one("a[href]")
            if not a_tag or not a_tag.get("href"):
                continue

            full_url = urljoin(self.base_url, a_tag["href"])
            if full_url in seen_urls:
                continue
            seen_urls.add(full_url)

            row_text = el.get_text(" | ", strip=True)
            title = a_tag.get_text(" ", strip=True) or row_text[:120]
            if len(title) < 5:
                continue

            pub_date = parse_turkish_date(row_text) or date.today()
            if pub_date < min_publish_date:
                continue

            is_pdf = full_url.lower().endswith(".pdf")
            results.append(
                RawIlan(
                    title=title[:300],
                    institution=title.split("-")[0].strip()[:200],
                    source=self.source_name,
                    source_url=full_url,
                    pdf_url=full_url if is_pdf else None,
                    publish_date=pub_date,
                    deadline=None,
                    raw_text=row_text,
                )
            )

        logger.info("[iskur_kurum_disi] %d ilan çekildi.", len(results))
        return results
