import logging
from datetime import date
from urllib.parse import urljoin

from config import settings
from models import RawIlan
from processing.classifier import clean_institution_name, extract_official_links, is_non_civil_service_ilan
from processing.dedup import parse_turkish_date
from scrapers.base import BaseScraper
from scrapers.registry import register_scraper

logger = logging.getLogger(__name__)


@register_scraper
class MemurlarNetScraper(BaseScraper):
    """Memurlar.net Kamu Personeli İlanları - Sadece temiz ilan metnini ve resmi kurum URL'sini çeker."""

    source_name = "memurlar_net"
    base_url = "https://ilan.memurlar.net"

    def scrape(self, min_publish_date: date) -> list[RawIlan]:
        results: list[RawIlan] = []
        seen_urls: set[str] = set()

        list_urls = [
            f"{self.base_url}/",
            f"{self.base_url}/kategori/mahalli-ilanlari/?Expire=false",           # Tüm belediyeler (Sayfa 1)
            f"{self.base_url}/kategori/mahalli-ilanlari/?Expire=false&page=2",    # Tüm belediyeler (Sayfa 2)
            f"{self.base_url}/kategori/4b-ilanlari/?Expire=false",                # 4/B & SBP (Sayfa 1)
            f"{self.base_url}/kategori/4b-ilanlari/?Expire=false&page=2",         # 4/B & SBP (Sayfa 2)
            f"{self.base_url}/kategori/kpss-a-ilanlari/?Expire=false",            # KPSS-A Uzman/Müfettiş Yrd.
            f"{self.base_url}/kategori/kpss-b-ilanlari/?Expire=false",            # KPSS-B Mühendis/4001/Memur
            f"{self.base_url}/kategori/daimi-isci-ilanlari/?Expire=false",        # KİT & Belediye Daimi İşçi (Sayfa 1)
            f"{self.base_url}/kategori/daimi-isci-ilanlari/?Expire=false&page=2", # KİT & Belediye Daimi İşçi (Sayfa 2)
            f"{self.base_url}/kategori/lakinma-ajansi/?Expire=false",             # Kalkınma Ajansları
            f"{self.base_url}/kategori/sydv-ilanlari/?Expire=false",              # SYDV (4001 alımları)
            f"{self.base_url}/kategori/genel-ilanlar/?Expire=false",              # Bankalar & Özel Statülü Kurumlar
            f"{self.base_url}/kategori/akademik-ilanlar-devlet/?Expire=false",    # Devlet Üni. Akademik
        ]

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
                full_url = f"https:{href}" if href.startswith("//") else urljoin(self.base_url, href)
                if full_url in seen_urls or not full_url.endswith(".html"):
                    continue
                seen_urls.add(full_url)

                title_text = a_tag.get_text(" ", strip=True)
                if len(title_text) < 8 or is_non_civil_service_ilan(self.source_name, title_text):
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

        content_box = soup.select_one("div.content-detail") or soup
        title_el = content_box.select_one("h1.title, h1")
        title = title_el.get_text(" ", strip=True) if title_el else fallback_title

        desc_el = content_box.select_one("h2.description")
        desc_text = desc_el.get_text(" ", strip=True) if desc_el else ""

        # YALNIZCA asıl ilan gövdesini al (yan menü ve reklam widget'larını temizle)
        detail_div = content_box.select_one("div.detail") or content_box.select_one("article")
        if detail_div:
            for junk in detail_div.select(".widget-article, script, style, .social"):
                junk.decompose()
            raw_text = detail_div.get_text("\n", strip=True)
        else:
            raw_text = desc_text

        # Yayın tarihi: <time datetime="2026-11-28T01:31">
        pub_date = date.today()
        time_el = content_box.select_one("time[datetime]")
        if time_el and time_el.get("datetime"):
            parsed_dt = parse_turkish_date(time_el["datetime"])
            if parsed_dt:
                pub_date = parsed_dt

        # Son başvuru tarihi: önce h2.description içinde ("Son başvuru tarihi 9 Aralık 2026"), yoksa metinde
        deadline = parse_turkish_date(desc_text) if "son başvuru" in desc_text.lower() else None
        if not deadline:
            for line in raw_text.splitlines():
                low = line.lower()
                if "son başvuru" in low or "bitiş tarih" in low:
                    deadline = parse_turkish_date(line)
                    if deadline:
                        break

        pdf_url = None
        if detail_div:
            pdf_link = detail_div.select_one("a[href$='.pdf'], a[href*='.pdf?']")
            if pdf_link and pdf_link.get("href"):
                href = pdf_link["href"]
                pdf_url = f"https:{href}" if href.startswith("//") else urljoin(self.base_url, href)

        institution = clean_institution_name(title)
        official_url, _ = extract_official_links(raw_text, url, pdf_url)

        return RawIlan(
            title=title[:300],
            institution=institution[:200],
            source=self.source_name,
            source_url=url,
            pdf_url=pdf_url or official_url,
            publish_date=pub_date,
            deadline=deadline,
            raw_text=raw_text,
        )
