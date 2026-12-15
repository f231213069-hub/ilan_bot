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
class KariyerKapisiScraper(BaseScraper):
    """CBİKO Kariyer Kapısı Kamu İşe Alım Portalı (isealimkariyerkapisi.cbiko.gov.tr)."""

    source_name = "kariyer_kapisi"
    base_url = "https://kariyerkapisi.gov.tr"
    candidate_urls = (
        "https://kariyerkapisi.gov.tr/",
        "https://isealimkariyerkapisi.cbiko.gov.tr/",
    )

    def scrape(self, min_publish_date: date) -> list[RawIlan]:
        results: list[RawIlan] = []
        seen_urls: set[str] = set()

        soup = None
        active_base = self.base_url
        for candidate in self.candidate_urls:
            try:
                soup = self.fetch_soup(candidate)
                active_base = candidate.rstrip("/")
                break
            except Exception as exc:
                logger.warning("[kariyer_kapisi] %s alınamadı: %s", candidate, exc)

        if soup is None:
            return results

        self.base_url = active_base

        links = soup.select("a[href*='IlanDetay'], a[href*='ilan-detay'], .ilan-card a, .card a")
        for a_tag in links[: settings.max_pages_per_source * 25]:
            href = a_tag.get("href")
            if not href:
                continue
            full_url = urljoin(self.base_url, href)
            if full_url in seen_urls or full_url == self.base_url:
                continue
            seen_urls.add(full_url)

            card = a_tag.find_parent("div", class_=True) or a_tag.parent
            card_text = card.get_text(" | ", strip=True) if card else a_tag.get_text(" ", strip=True)
            title = a_tag.get_text(" ", strip=True)
            if len(title) < 6:
                continue

            pub_date = parse_turkish_date(card_text) or date.today()
            if pub_date < min_publish_date:
                continue

            detail = self._scrape_detail(full_url, title, pub_date)
            if detail and detail.publish_date >= min_publish_date:
                results.append(detail)

        logger.info("[kariyer_kapisi] %d ilan çekildi.", len(results))
        return results

    def _scrape_detail(self, url: str, fallback_title: str, fallback_pub: date) -> RawIlan | None:
        try:
            soup = self.fetch_soup(url)
        except Exception as exc:
            logger.warning("[kariyer_kapisi] Detay alınamadı (%s): %s", url, exc)
            return None

        title_el = soup.select_one("h1, h2, .ilan-baslik")
        title = title_el.get_text(" ", strip=True) if title_el else fallback_title

        inst_el = soup.select_one(".kurum-adi, .kurum, h3")
        institution = inst_el.get_text(" ", strip=True) if inst_el else title.split("-")[0].strip()

        pdf_link = soup.select_one("a[href$='.pdf'], a[href*='.pdf?']")
        pdf_url = urljoin(self.base_url, pdf_link["href"]) if pdf_link and pdf_link.get("href") else None

        body = soup.select_one("main, .ilan-detay, .content, article") or soup.body
        raw_text = body.get_text("\n", strip=True) if body else ""

        deadline = None
        for line in raw_text.splitlines():
            low = line.lower()
            if "son başvuru" in low or "bitiş" in low:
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
