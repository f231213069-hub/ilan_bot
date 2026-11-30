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
class YokAkademikScraper(BaseScraper):
    """YÖK Akademik İlan Portalı (ilan.yok.gov.tr)."""

    source_name = "yok_akademik"
    base_url = "https://ilan.yok.gov.tr"

    def scrape(self, min_publish_date: date) -> list[RawIlan]:
        results: list[RawIlan] = []
        seen_urls: set[str] = set()

        try:
            soup = self.fetch_soup(f"{self.base_url}/")
        except Exception as exc:
            logger.error("[yok_akademik] Liste sayfası alınamadı: %s", exc)
            return results

        rows = soup.select("table tbody tr, .ilan-row")
        for row in rows[: settings.max_pages_per_source * 25]:
            a_tag = row.select_one("a[href]")
            if not a_tag:
                continue
            full_url = urljoin(self.base_url, a_tag["href"])
            if full_url in seen_urls:
                continue
            seen_urls.add(full_url)

            cols = [td.get_text(" ", strip=True) for td in row.select("td")]
            row_text = " | ".join(cols) if cols else row.get_text(" ", strip=True)
            institution = cols[0] if len(cols) >= 1 else "Üniversite"
            title = cols[1] if len(cols) >= 2 else a_tag.get_text(" ", strip=True)

            pub_date = parse_turkish_date(cols[2]) if len(cols) >= 3 else (parse_turkish_date(row_text) or date.today())
            deadline = parse_turkish_date(cols[3]) if len(cols) >= 4 else None

            if pub_date < min_publish_date:
                continue

            results.append(
                RawIlan(
                    title=f"{title} (Akademik İlan)"[:300],
                    institution=institution[:200],
                    source=self.source_name,
                    source_url=full_url,
                    pdf_url=full_url if full_url.lower().endswith(".pdf") else None,
                    publish_date=pub_date,
                    deadline=deadline,
                    raw_text=row_text,
                )
            )

        logger.info("[yok_akademik] %d akademik ilan çekildi.", len(results))
        return results
