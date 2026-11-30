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
class MemurlarNetScraper(BaseScraper):
    """Memurlar.net Kamu Personeli İlanları (ilan.memurlar.net)."""

    source_name = "memurlar_net"
    base_url = "https://ilan.memurlar.net"

    def scrape(self, min_publish_date: date) -> list[RawIlan]:
        results: list[RawIlan] = []
        seen_urls: set[str] = set()

        list_urls = [
            f"{self.base_url}/",
            f"{self.base_url}/?page=2",
            f"{self.base_url}/?page=3",
        ][: settings.max_pages_per_source]

        for url in list_urls:
            try:
                soup = self.fetch_soup(url)
            except Exception as exc:
                logger.error("[memurlar_net] Sayfa alınamadı (%s): %s", url, exc)
                continue

            cards = soup.select("a[href*='/ilan/']")
            for a_tag in cards:
                href = a_tag.get("href")
                if not href:
                    continue
                if href.startswith("//"):
                    full_url = f"https:{href}"
                else:
                    full_url = urljoin(self.base_url, href)

                if full_url in seen_urls or not full_url.endswith(".html"):
                    continue
                seen_urls.add(full_url)

                title_text = a_tag.get_text(" ", strip=True)
                if len(title_text) < 8:
                    continue

                detail = self._scrape_detail(full_url, title_text)
                if detail and detail.publish_date >= min_publish_date:
                    results.append(detail)

        logger.info("[memurlar_net] %d ilan çekildi.", len(results))
        return results

    def _scrape_detail(self, url: str, fallback_title: str) -> RawIlan | None:
        try:
            soup = self.fetch_soup(url)
        except Exception as exc:
            logger.warning("[memurlar_net] Detay alınamadı (%s): %s", url, exc)
            return None

        title_el = soup.select_one("h1")
        title = title_el.get_text(" ", strip=True) if title_el else fallback_title

        article = soup.select_one("article, .Detail, .ilan-detay, main") or soup.body
        raw_text = article.get_text("\n", strip=True) if article else ""

        pub_date = date.today()
        deadline = None
        for line in raw_text.splitlines():
            low = line.lower()
            if ("yayın" in low or "ilan tarihi" in low) and parse_turkish_date(line):
                pub_date = parse_turkish_date(line) or pub_date
            if ("son başvuru" in low or "bitiş" in low) and not deadline:
                deadline = parse_turkish_date(line)

        pdf_url = None
        pdf_link = soup.select_one("a[href$='.pdf'], a[href*='.pdf?']")
        if pdf_link and pdf_link.get("href"):
            href = pdf_link["href"]
            pdf_url = f"https:{href}" if href.startswith("//") else urljoin(self.base_url, href)

        institution = " ".join(title.split()[:4])

        return RawIlan(
            title=title[:300],
            institution=institution[:200],
            source=self.source_name,
            source_url=url,
            pdf_url=pdf_url,
            publish_date=pub_date,
            deadline=deadline,
            raw_text=raw_text,
        )
