import logging
import re
from datetime import date
from urllib.parse import urljoin

from config import settings
from models import RawIlan
from processing.classifier import clean_institution_name
from processing.dedup import parse_turkish_date
from processing.pdf_extractor import extract_text_from_pdf_bytes
from scrapers.base import BaseScraper
from scrapers.registry import register_scraper

logger = logging.getLogger(__name__)


@register_scraper
class KamuIlanSBBScraper(BaseScraper):
    """Cumhurbaşkanlığı Strateji ve Bütçe Başkanlığı Resmi Kamu İlan Portalı (kamuilan.sbb.gov.tr)."""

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

        links = soup.select("a[href*='ilanDetay.aspx']")
        seen_urls: set[str] = set()

        for a_tag in links[: settings.max_pages_per_source * 20]:
            href = a_tag.get("href")
            if not href:
                continue
            full_url = urljoin(self.base_url, href)
            if full_url in seen_urls:
                continue
            seen_urls.add(full_url)

            inst_el = a_tag.select_one("span.black")
            role_el = a_tag.select_one("span.patrol")
            date_el = a_tag.select_one("span.h5date")

            institution = inst_el.get_text(" ", strip=True) if inst_el else ""
            role_text = role_el.get_text(" ", strip=True) if role_el else a_tag.get_text(" ", strip=True)
            date_range = date_el.get_text(" ", strip=True) if date_el else ""

            if len(role_text) < 4:
                continue

            title = f"{institution} - {role_text}" if institution and institution not in role_text else role_text
            clean_inst = institution or clean_institution_name(title)

            # Tarih aralığı örn: "30 Kasım - 15 Aralık" veya başlık içinde "( 14 Aralık - 29 Aralık)"
            deadline = None
            range_src = date_range
            if "-" not in range_src:
                m_range = re.search(r"\(([^)]+-\s*[^)]+)\)", title)
                if m_range:
                    range_src = m_range.group(1)
            if "-" in range_src:
                end_part = range_src.split("-")[-1].strip()
                today = date.today()
                parsed_dl = parse_turkish_date(f"{end_part} {today.year}")
                if parsed_dl:
                    if (today - parsed_dl).days > 180:
                        parsed_dl = parsed_dl.replace(year=parsed_dl.year + 1)
                    deadline = parsed_dl

            raw_text = self._fetch_detail_or_pdf(full_url, title, date_range)
            results.append(
                RawIlan(
                    title=title[:300],
                    institution=clean_inst[:200],
                    source=self.source_name,
                    source_url=full_url,
                    pdf_url=full_url,
                    publish_date=date.today(),
                    deadline=deadline,
                    raw_text=raw_text,
                )
            )

        logger.info("[kamuilan_sbb] %d resmi ilan çekildi.", len(results))
        return results

    def _fetch_detail_or_pdf(self, url: str, fallback_title: str, date_range: str) -> str:
        try:
            resp = self.client.get(url, headers={"Referer": f"{self.base_url}/"})
            resp.raise_for_status()
            ctype = resp.headers.get("content-type", "").lower()
            if "pdf" in ctype or resp.content[:4] == b"%PDF":
                pdf_text = extract_text_from_pdf_bytes(resp.content, max_pages=10)
                if pdf_text:
                    return pdf_text
            return f"{fallback_title}\nBaşvuru Tarihleri: {date_range}"
        except Exception as exc:
            logger.debug("[kamuilan_sbb] PDF/Detay alınamadı (%s): %s", url, exc)
            return f"{fallback_title}\nBaşvuru Tarihleri: {date_range}"
