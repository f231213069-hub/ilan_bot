import logging
from datetime import date
from urllib.parse import urljoin

from models import RawIlan
from processing.dedup import parse_turkish_date, tr_lower
from scrapers.base import BaseScraper
from scrapers.registry import register_scraper

logger = logging.getLogger(__name__)


@register_scraper
class OsymScraper(BaseScraper):
    """ÖSYM Merkezi Yerleştirme Duyuruları (osym.gov.tr - KPSS-2026/2, 2027/1 vb.)."""

    source_name = "osym"
    base_url = "https://www.osym.gov.tr"

    def scrape(self, min_publish_date: date) -> list[RawIlan]:
        results: list[RawIlan] = []
        seen_urls: set[str] = set()

        soup = None
        for candidate in (
            f"{self.base_url}/TR,8797/duyurular.html",
            f"{self.base_url}/",
        ):
            try:
                soup = self.fetch_soup(candidate)
                break
            except Exception as exc:
                logger.warning("[osym] %s alınamadı: %s", candidate, exc)

        if soup is None:
            return results

        for a_tag in soup.select("a[href]"):
            title = a_tag.get_text(" ", strip=True)
            low = tr_lower(title)
            if "kpss" not in low or not any(
                k in low for k in ("tercih", "yerleştirme", "kılavuz", "atama", "kadro")
            ):
                continue

            full_url = urljoin(self.base_url, a_tag["href"])
            if full_url in seen_urls:
                continue
            seen_urls.add(full_url)

            parent_text = a_tag.parent.get_text(" ", strip=True) if a_tag.parent else title
            pub_date = parse_turkish_date(parent_text) or date.today()
            if pub_date < min_publish_date:
                continue

            raw_text = ""
            pdf_url = None
            try:
                detail_soup = self.fetch_soup(full_url)
                raw_text = detail_soup.get_text("\n", strip=True)
                pdf_link = detail_soup.select_one("a[href$='.pdf']")
                if pdf_link and pdf_link.get("href"):
                    pdf_url = urljoin(self.base_url, pdf_link["href"])
            except Exception:
                raw_text = title

            deadline = None
            for line in raw_text.splitlines():
                if "son" in tr_lower(line) and ("tercih" in tr_lower(line) or "başvuru" in tr_lower(line)):
                    deadline = parse_turkish_date(line)
                    if deadline:
                        break

            results.append(
                RawIlan(
                    title=title[:300],
                    institution="ÖSYM (Merkezi Yerleştirme)",
                    source=self.source_name,
                    source_url=full_url,
                    pdf_url=pdf_url,
                    publish_date=pub_date,
                    deadline=deadline,
                    raw_text=raw_text,
                )
            )

        logger.info("[osym] %d KPSS duyurusu çekildi.", len(results))
        return results
