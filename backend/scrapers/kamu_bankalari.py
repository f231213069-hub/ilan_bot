import logging
from datetime import date
from urllib.parse import urljoin

from models import RawIlan
from processing.dedup import parse_turkish_date, tr_lower
from scrapers.base import BaseScraper
from scrapers.registry import register_scraper

logger = logging.getLogger(__name__)

BANK_KEYWORDS = (
    "uzman", "müfettiş", "mühendis", "bilişim", "yazılım", "sistem",
    "sınav", "alım", "kariyer", "servis görevlisi", "bt ", "teknoloji",
)


BANK_NAV_BLACKLIST = (
    "ziraat'te kariyer", "mülakat planı", "mülakat sorgulama", "işe alım duyuruları",
    "insan kaynakları", "kariyer fırsatları", "404",
)


@register_scraper
class KamuBankalariScraper(BaseScraper):
    """Kamu Bankaları İK Duyuruları (Ziraat, Halkbank, VakıfBank, TCMB)."""

    source_name = "kamu_bankalari"
    portals = [
        ("T.C. Merkez Bankası (TCMB)", "https://insankaynaklari.tcmb.gov.tr"),
        ("Ziraat Bankası", "https://www.ziraatbank.com.tr/tr/bankamiz/insan-kaynaklari/duyurular"),
        ("Halkbank", "https://www.halkbank.com.tr/tr/bankamiz/insan-kaynaklari.html"),
        ("VakıfBank", "https://www.vakifbank.com.tr/tr/hakkimizda/insan-kaynaklari/ise-alim"),
    ]

    def scrape(self, min_publish_date: date) -> list[RawIlan]:
        results: list[RawIlan] = []
        seen_urls: set[str] = set()

        for institution, base_url in self.portals:
            try:
                soup = self.fetch_soup(base_url)
            except Exception as exc:
                logger.debug("[kamu_bankalari] %s alınamadı: %s", base_url, exc)
                continue

            for a_tag in soup.select("a[href]"):
                text = a_tag.get_text(" ", strip=True)
                low = tr_lower(text)
                href = a_tag["href"].strip()
                if (
                    len(text) < 12
                    or href.startswith("#")
                    or "javascript:" in href.lower()
                    or any(b in low for b in BANK_NAV_BLACKLIST)
                    or not any(k in low for k in BANK_KEYWORDS)
                ):
                    continue

                full_url = urljoin(base_url, href)
                if (
                    full_url in seen_urls
                    or "#" in full_url
                    or full_url.rstrip("/") == base_url.rstrip("/")
                ):
                    continue
                seen_urls.add(full_url)

                parent_text = a_tag.parent.get_text(" | ", strip=True) if a_tag.parent else text
                pub_date = parse_turkish_date(parent_text) or date.today()
                if pub_date < min_publish_date:
                    continue

                results.append(
                    RawIlan(
                        title=text[:300],
                        institution=institution,
                        source=self.source_name,
                        source_url=full_url,
                        pdf_url=full_url if full_url.lower().endswith(".pdf") else None,
                        publish_date=pub_date,
                        deadline=None,
                        raw_text=parent_text,
                    )
                )

        logger.info("[kamu_bankalari] %d banka ilanı çekildi.", len(results))
        return results
