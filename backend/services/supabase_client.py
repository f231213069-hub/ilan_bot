import logging
from datetime import datetime, timezone
from typing import Any

from supabase import Client, create_client

from config import settings
from models import ProcessedIlan
from processing.dedup import SOURCE_PRIORITY, are_duplicate_ilanlar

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

    def get_existing_rows(self) -> list[dict[str, Any]]:
        """Mevcut ilanların mükerrer kontrolü için hafif alanlarını çeker."""
        resp = (
            self.client.table("ilanlar")
            .select(
                "id,source,source_url,content_hash,institution,title,deadline,"
                "publish_date,quota,category_tag,is_ce_eligible"
            )
            .execute()
        )
        return resp.data or []

    def upsert_ilanlar(self, items: list[ProcessedIlan]) -> tuple[list[dict[str, Any]], int]:
        """Yeni ilanları ekler, mevcutları günceller, çapraz kaynak mükerrerlerini birleştirir."""
        if not items:
            return [], 0

        existing_rows = self.get_existing_rows()
        by_url = {r["source_url"]: r for r in existing_rows if r.get("source_url")}
        by_hash = {r["content_hash"]: r for r in existing_rows if r.get("content_hash")}

        new_rows: list[dict[str, Any]] = []
        updated_count = 0

        for item in items:
            row = item.to_db_dict()
            matched = by_url.get(item.source_url) or by_hash.get(item.content_hash)
            if matched is None:
                for ex in existing_rows:
                    if are_duplicate_ilanlar(row, ex):
                        matched = ex
                        break

            if matched is not None:
                # Mevcut kaydı güncelle (resmi kaynak önceliğini ve dolu alanları koru)
                update_payload: dict[str, Any] = {
                    "is_active": row["is_active"],
                }
                same_url = matched.get("source_url") == item.source_url
                incoming_better = (
                    SOURCE_PRIORITY.get(item.source, 0)
                    >= SOURCE_PRIORITY.get(matched.get("source", ""), 0)
                )
                if same_url or incoming_better:
                    update_payload.update(
                        {
                            "institution": row["institution"],
                            "pdf_url": row["pdf_url"],
                            "is_ce_eligible": row["is_ce_eligible"] or bool(matched.get("is_ce_eligible")),
                            "is_shared_pool": row["is_shared_pool"],
                            "requires_experience": row["requires_experience"],
                            "category_tag": row["category_tag"],
                            "tags": row["tags"],
                            "summary_json": row["summary_json"],
                            "raw_text": row["raw_text"],
                        }
                    )
                    if row["deadline"] or not matched.get("deadline"):
                        update_payload["deadline"] = row["deadline"]
                else:
                    # Daha düşük öncelikli kaynak: sadece eksik deadline veya CE=True bilgisini zenginleştir
                    if row["is_ce_eligible"] and not matched.get("is_ce_eligible"):
                        update_payload["is_ce_eligible"] = True
                        update_payload["is_shared_pool"] = row["is_shared_pool"]
                        update_payload["category_tag"] = row["category_tag"]
                        update_payload["tags"] = row["tags"]
                    if row["deadline"] and not matched.get("deadline"):
                        update_payload["deadline"] = row["deadline"]

                if matched.get("id"):
                    (
                        self.client.table("ilanlar")
                        .update(update_payload)
                        .eq("id", matched["id"])
                        .execute()
                    )
                    updated_count += 1
            else:
                new_rows.append(row)
                by_url[item.source_url] = row
                by_hash[item.content_hash] = row
                existing_rows.append(row)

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
