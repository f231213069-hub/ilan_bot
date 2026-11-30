import logging
from datetime import date, timedelta
from urllib.parse import urljoin

from models import RawIlan
from processing.dedup import parse_turkish_date, tr_lower
from scrapers.base import BaseScraper
from scrapers.registry import register_scraper

logger = logging.getLogger(__name__)

# Resmi Gazete Çeşitli İlanlar'da personel alımı sinyalleri
PERSONNEL_KEYWORDS = (
    "personel", "uzman yardımc", "müfettiş yardımc", "bilişim",
    "mühendis", "memur", "öğretim üyesi", "öğretim görevlisi",
    "araştırma görevlisi", "sınav ilanı", "alım ilanı", "sözleşmeli",
)


@register_scraper
class ResmiGazeteScraper(BaseScraper):
    """T.C. Resmi Gazete - Çeşitli İlanlar (resmigazete.gov.tr)."""

    source_name = "resmigazete"
    base_url = "https://www.resmigazete.gov.tr"

    def scrape(self, min_publish_date: date, days_back: int = 3) -> list[RawIlan]:
        results: list[RawIlan] = []
        today = date.today()

        for offset in range(days_back):
            target_date = today - timedelta(days=offset)
            if target_date < min_publish_date:
                break

            url = (
                f"{self.base_url}/ilanlar/eskiilanlar/"
                f"{target_date.year}/{target_date.month:02d}/"
                f"{target_date.strftime('%Y%m%d')}-4.htm"
            )
            try:
                soup = self.fetch_soup(url)
            except Exception as exc:
                logger.debug("[resmigazete] %s tarihli ilan sayfası alınamadı: %s", target_date, exc)
                continue

            for a_tag in soup.select("a[href]"):
                text = a_tag.get_text(" ", strip=True)
                low = tr_lower(text)
                if len(text) < 10 or not any(k in low for k in PERSONNEL_KEYWORDS):
                    continue

                full_url = urljoin(url, a_tag["href"])
                pdf_url = full_url if full_url.lower().endswith(".pdf") else None

                raw_text = ""
                if not pdf_url:
                    try:
                        detail_soup = self.fetch_soup(full_url)
                        raw_text = detail_soup.get_text("\n", strip=True)
                    except Exception:
                        raw_text = text

                deadline = None
                for line in raw_text.splitlines():
                    if "son başvuru" in tr_lower(line):
                        deadline = parse_turkish_date(line)
                        if deadline:
                            break

                results.append(
                    RawIlan(
                        title=text[:300],
                        institution=text.split(":")[0][:200],
                        source=self.source_name,
                        source_url=full_url,
                        pdf_url=pdf_url,
                        publish_date=target_date,
                        deadline=deadline,
                        raw_text=raw_text,
                    )
                )

        logger.info("[resmigazete] %d personel ilanı çekildi.", len(results))
        return results
