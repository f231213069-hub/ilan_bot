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
class KamuIlanSBBScraper(BaseScraper):
    """Strateji ve Bütçe Başkanlığı - Kamu İlan Portalı (kamuilan.sbb.gov.tr)."""

    source_name = "kamuilan_sbb"
    base_url = "https://kamuilan.sbb.gov.tr"

    def scrape(self, min_publish_date: date) -> list[RawIlan]:
        results: list[RawIlan] = []
        list_url = f"{self.base_url}/"

        try:
            soup = self.fetch_soup(list_url)
        except Exception as exc:
            logger.error("[kamuilan_sbb] Liste sayfası alınamadı: %s", exc)
            return results

        # SBB portalındaki ilan satırlarını / kartlarını yakala
        links = soup.select("a[href*='ilanDetay'], a[href*='IlanDetay'], .ilan-item a, table tbody tr a")
        seen_urls: set[str] = set()

        for a_tag in links[: settings.max_pages_per_source * 20]:
            href = a_tag.get("href")
            if not href:
                continue
            full_url = urljoin(self.base_url, href)
            if full_url in seen_urls:
                continue
            seen_urls.add(full_url)

            title_text = a_tag.get_text(" ", strip=True)
            if len(title_text) < 5:
                continue

            # Satır veya kart içinden tarih/kurum bilgisi çıkarmayı dene
            row = a_tag.find_parent("tr") or a_tag.find_parent("div")
            row_text = row.get_text(" | ", strip=True) if row else title_text

            pub_date = parse_turkish_date(row_text) or date.today()
            if pub_date < min_publish_date:
                continue

            detail = self._scrape_detail(full_url, title_text, pub_date)
            if detail and detail.publish_date >= min_publish_date:
                results.append(detail)

        logger.info("[kamuilan_sbb] %d ilan çekildi.", len(results))
        return results

    def _scrape_detail(self, url: str, fallback_title: str, fallback_pub: date) -> RawIlan | None:
        try:
            soup = self.fetch_soup(url)
        except Exception as exc:
            logger.warning("[kamuilan_sbb] Detay alınamadı (%s): %s", url, exc)
            return None

        title_el = soup.select_one("h1, h2, .ilan-baslik, .card-title")
        title = title_el.get_text(" ", strip=True) if title_el else fallback_title

        inst_el = soup.select_one(".kurum-adi, .institution, h3")
        institution = inst_el.get_text(" ", strip=True) if inst_el else title.split("-")[0].strip()

        pdf_url = None
        pdf_link = soup.select_one("a[href$='.pdf'], a[href*='.pdf?']")
        if pdf_link and pdf_link.get("href"):
            pdf_url = urljoin(self.base_url, pdf_link["href"])

        main_content = soup.select_one("main, .ilan-detay, .content, article") or soup.body
        raw_text = main_content.get_text("\n", strip=True) if main_content else ""

        # Metin içinden son başvuru tarihini bulmaya çalış
        deadline = None
        for line in raw_text.splitlines():
            low = line.lower()
            if "son başvuru" in low or "bitiş tarih" in low:
                deadline = parse_turkish_date(line)
                if deadline:
                    break

        return RawIlan(
            title=title[:300],
            institution=institution[:200],
            source=self.source_name,
            source_url=url,
            pdf_url=pdf_url,
            publish_date=fallback_pub,
            deadline=deadline,
            raw_text=raw_text,
        )
