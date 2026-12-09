import logging
from datetime import date
from urllib.parse import urljoin

from config import settings
from models import RawIlan
from processing.classifier import clean_institution_name
from processing.dedup import parse_turkish_date
from scrapers.base import BaseScraper
from scrapers.registry import register_scraper

logger = logging.getLogger(__name__)


@register_scraper
class IskurKurumDisiScraper(BaseScraper):
    """İŞKUR Kurum Dışı Kamu İşçi Alımı İlanları (Belediye şirketleri: İSBAK, İSPER, BELKA, TESKİ vb.)."""

    source_name = "iskur_kurum_disi"
    base_url = "https://www.iskur.gov.tr"
    candidate_paths = [
        "/ilanlar/kurumdisi-kamu-isci-alim-ilanlari/",
        "/ilanlar/kurum-disi-kamu-isci-alimi-ilanlari/",
        "/baglantilar/kurum-disi-kamu-isci-alimi-ilanlari/",
    ]

    def scrape(self, min_publish_date: date) -> list[RawIlan]:
        results: list[RawIlan] = []
        seen_urls: set[str] = set()

        soup = None
        for path in self.candidate_paths:
            try:
                url = urljoin(self.base_url, path)
                resp = self.client.get(
                    url,
                    headers={
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                        "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
                        "Referer": "https://www.iskur.gov.tr/",
                    },
                )
                if resp.status_code == 200 and len(resp.text) > 1500:
                    from bs4 import BeautifulSoup
                    soup = BeautifulSoup(resp.text, "lxml")
                    break
            except Exception as exc:
                logger.debug("[iskur_kurum_disi] %s denenirken hata: %s", path, exc)

        if soup is None:
            logger.warning("[iskur_kurum_disi] İŞKUR sayfası erişilemedi veya koruma döndü.")
            return results

        rows = soup.select("table tbody tr, a[href*='/medya/'][href$='.pdf'], a[href$='.pdf']")
        for el in rows[: settings.max_pages_per_source * 35]:
            a_tag = el if el.name == "a" else el.select_one("a[href]")
            if not a_tag or not a_tag.get("href"):
                continue

            full_url = urljoin(self.base_url, a_tag["href"])
            if full_url in seen_urls:
                continue
            seen_urls.add(full_url)

            row_text = el.get_text(" | ", strip=True)
            title = a_tag.get_text(" ", strip=True) or row_text[:140]
            if len(title) < 4:
                continue

            pub_date = parse_turkish_date(row_text) or date.today()
            if pub_date < min_publish_date:
                continue

            is_pdf = full_url.lower().endswith(".pdf")
            results.append(
                RawIlan(
                    title=title[:300],
                    institution=clean_institution_name(title),
                    source=self.source_name,
                    source_url=full_url,
                    pdf_url=full_url if is_pdf else None,
                    publish_date=pub_date,
                    deadline=None,
                    raw_text=row_text,
                )
            )

        logger.info("[iskur_kurum_disi] %d İŞKUR kurum dışı ilanı çekildi.", len(results))
        return results
