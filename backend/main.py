import argparse
import logging
import sys
from typing import Any

from config import settings
from models import ProcessedIlan, RawIlan
from processing.classifier import classify_ilan, compute_is_active
from processing.dedup import compute_content_hash
from processing.pdf_extractor import extract_text_from_pdf_url
from processing.summarizer import summarize_ilan
from scrapers.registry import get_scrapers
from services.fcm_notifier import notify_new_ce_ilanlar
from services.supabase_client import SupabaseRepository

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("kpss_bot")


def process_raw_ilan(raw: RawIlan) -> ProcessedIlan:
    # Ham metin çok kısaysa ve PDF linki varsa PDF'ten metin çıkar
    if len(raw.raw_text.strip()) < 200 and raw.pdf_url:
        pdf_text = extract_text_from_pdf_url(raw.pdf_url)
        if pdf_text:
            raw.raw_text = f"{raw.raw_text}\n\n{pdf_text}".strip()

    cls = classify_ilan(raw)
    summary = summarize_ilan(raw, cls)
    content_hash = compute_content_hash(raw.institution, raw.title, raw.deadline)
    is_active = compute_is_active(raw.deadline)

    return ProcessedIlan(
        title=raw.title,
        institution=raw.institution,
        source=raw.source,
        source_url=raw.source_url,
        pdf_url=raw.pdf_url,
        content_hash=content_hash,
        publish_date=raw.publish_date,
        deadline=raw.deadline,
        is_active=is_active,
        is_ce_eligible=cls.is_ce_eligible,
        is_shared_pool=cls.is_shared_pool,
        requires_experience=cls.requires_experience,
        category_tag=cls.category_tag,
        tags=cls.tags,
        kpss_type=cls.kpss_type,
        min_kpss_score=cls.min_kpss_score,
        yds_requirement=cls.yds_requirement,
        quota=cls.quota,
        summary_json=summary,
        raw_text=raw.raw_text,
    )


def run_pipeline(only_sources: list[str] | None = None, dry_run: bool = False) -> None:
    scrapers = get_scrapers(only=only_sources)
    source_names = [s.source_name for s in scrapers]
    logger.info("Pipeline başlatılıyor. Kaynaklar: %s (dry_run=%s)", source_names, dry_run)

    repo: SupabaseRepository | None = None
    run_id: str | None = None
    if not dry_run:
        repo = SupabaseRepository()
        run_id = repo.start_run(source_names)

    all_processed: list[ProcessedIlan] = []
    seen_hashes: set[str] = set()
    errors: dict[str, Any] = {}

    for scraper in scrapers:
        try:
            raw_items = scraper.scrape(min_publish_date=settings.min_publish_date)
            for raw in raw_items:
                if raw.publish_date < settings.min_publish_date:
                    continue
                processed = process_raw_ilan(raw)
                if processed.content_hash in seen_hashes:
                    continue
                seen_hashes.add(processed.content_hash)
                all_processed.append(processed)
        except Exception as exc:
            logger.exception("[%s] Scraper hatası: %s", scraper.source_name, exc)
            errors[scraper.source_name] = str(exc)
        finally:
            scraper.close()

    logger.info("Toplam %d benzersiz ilan işlendi.", len(all_processed))

    if dry_run:
        ce_no_exp = sum(1 for x in all_processed if x.is_ce_eligible and not x.requires_experience)
        ce_exp = sum(1 for x in all_processed if x.is_ce_eligible and x.requires_experience)
        other = len(all_processed) - ce_no_exp - ce_exp
        logger.info(
            "[DRY RUN] PC Müh. Deneyimsiz: %d | PC Müh. Deneyimli: %d | Diğer: %d",
            ce_no_exp, ce_exp, other,
        )
        return

    assert repo is not None
    try:
        inserted_rows, updated_count = repo.upsert_ilanlar(all_processed)
        expired_count = repo.refresh_active_statuses()
        notified_ids = notify_new_ce_ilanlar(inserted_rows)
        if notified_ids:
            repo.mark_notified(notified_ids)

        status = "partial" if errors else "success"
        repo.finish_run(
            run_id=run_id,
            status=status,
            new_count=len(inserted_rows),
            updated_count=updated_count,
            error_summary=errors,
        )
        logger.info(
            "Pipeline tamamlandı. Yeni: %d, Güncellenen: %d, Süresi Dolan: %d, Bildirim: %d",
            len(inserted_rows), updated_count, expired_count, len(notified_ids),
        )
    except Exception as exc:
        logger.exception("Veritabanı yazma hatası: %s", exc)
        errors["db"] = str(exc)
        repo.finish_run(run_id=run_id, status="failed", new_count=0, updated_count=0, error_summary=errors)
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="KPSS & Kamu İlan Takip Botu")
    parser.add_argument("--sources", nargs="*", help="Sadece belirli kaynakları çalıştır (ör: kamuilan_sbb memurlar_net)")
    parser.add_argument("--dry-run", action="store_true", default=settings.dry_run, help="DB'ye yazmadan test et")
    args = parser.parse_args()
    run_pipeline(only_sources=args.sources, dry_run=args.dry_run)
