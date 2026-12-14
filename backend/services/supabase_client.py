import logging
from datetime import datetime, timezone
from typing import Any

from supabase import Client, create_client

from config import settings
from models import ProcessedIlan

logger = logging.getLogger(__name__)


class SupabaseRepository:
    def __init__(self) -> None:
        if not settings.supabase_url or not settings.supabase_service_role_key:
            raise ValueError("SUPABASE_URL ve SUPABASE_SERVICE_ROLE_KEY tanımlanmalıdır.")
        self.client: Client = create_client(
            settings.supabase_url,
            settings.supabase_service_role_key,
        )

    def start_run(self, sources: list[str]) -> str | None:
        resp = (
            self.client.table("scrape_runs")
            .insert({"sources_checked": sources, "status": "running"})
            .execute()
        )
        if resp.data:
            return resp.data[0]["id"]
        return None

    def finish_run(
        self,
        run_id: str | None,
        status: str,
        new_count: int,
        updated_count: int,
        error_summary: dict[str, Any] | None = None,
    ) -> None:
        if not run_id:
            return
        (
            self.client.table("scrape_runs")
            .update(
                {
                    "finished_at": datetime.now(timezone.utc).isoformat(),
                    "status": status,
                    "new_count": new_count,
                    "updated_count": updated_count,
                    "error_summary": error_summary or {},
                }
            )
            .eq("id", run_id)
            .execute()
        )

    def get_existing_keys(self) -> tuple[set[str], set[str]]:
        """Mevcut source_url ve content_hash değerlerini çeker (mükerrer kontrolü için)."""
        resp = self.client.table("ilanlar").select("source_url,content_hash").execute()
        urls: set[str] = set()
        hashes: set[str] = set()
        for row in resp.data or []:
            if row.get("source_url"):
                urls.add(row["source_url"])
            if row.get("content_hash"):
                hashes.add(row["content_hash"])
        return urls, hashes

    def upsert_ilanlar(self, items: list[ProcessedIlan]) -> tuple[list[dict[str, Any]], int]:
        """Yeni ilanları ekler, mevcutları günceller. Yeni eklenen PC Müh. ilanlarını döndürür."""
        if not items:
            return [], 0

        existing_urls, existing_hashes = self.get_existing_keys()
        new_rows: list[dict[str, Any]] = []
        updated_count = 0

        for item in items:
            row = item.to_db_dict()
            if item.source_url in existing_urls or item.content_hash in existing_hashes:
                # Mevcut ilanın kurum, resmi link, aktiflik, sınıflandırma ve özet bilgilerini güncelle
                (
                    self.client.table("ilanlar")
                    .update(
                        {
                            "institution": row["institution"],
                            "pdf_url": row["pdf_url"],
                            "deadline": row["deadline"],
                            "is_active": row["is_active"],
                            "is_ce_eligible": row["is_ce_eligible"],
                            "is_shared_pool": row["is_shared_pool"],
                            "requires_experience": row["requires_experience"],
                            "category_tag": row["category_tag"],
                            "tags": row["tags"],
                            "summary_json": row["summary_json"],
                            "raw_text": row["raw_text"],
                        }
                    )
                    .eq("source_url", item.source_url)
                    .execute()
                )
                updated_count += 1
            else:
                new_rows.append(row)
                existing_urls.add(item.source_url)
                existing_hashes.add(item.content_hash)

        inserted: list[dict[str, Any]] = []
        for row in new_rows:
            try:
                resp = (
                    self.client.table("ilanlar")
                    .upsert(row, on_conflict="source_url")
                    .execute()
                )
                if resp.data:
                    inserted.extend(resp.data)
            except Exception as exc:
                logger.warning(
                    "İlan eklenemedi/atlandı (%s): %s",
                    row.get("source_url"),
                    exc,
                )

        return inserted, updated_count

    def mark_notified(self, ilan_ids: list[str]) -> None:
        if not ilan_ids:
            return
        self.client.table("ilanlar").update({"is_notified": True}).in_("id", ilan_ids).execute()

    def refresh_active_statuses(self) -> int:
        resp = self.client.rpc("refresh_active_statuses").execute()
        return int(resp.data or 0)
