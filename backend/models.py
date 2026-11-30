from datetime import date
from typing import Any
from pydantic import BaseModel, Field


class RawIlan(BaseModel):
    """Scraper'lardan ham olarak dönen ilan nesnesi."""
    title: str
    institution: str
    source: str
    source_url: str
    pdf_url: str | None = None
    publish_date: date
    deadline: date | None = None
    raw_text: str = ""
    extra_hints: dict[str, Any] = Field(default_factory=dict)


class ProcessedIlan(BaseModel):
    """Sınıflandırılmış, özetlenmiş ve Supabase `ilanlar` tablosuna yazılmaya hazır ilan."""
    title: str
    institution: str
    source: str
    source_url: str
    pdf_url: str | None = None
    content_hash: str

    publish_date: date
    deadline: date | None = None
    is_active: bool = True

    is_ce_eligible: bool = False
    is_shared_pool: bool = False
    requires_experience: bool = False
    category_tag: str = "Diger"
    tags: list[str] = Field(default_factory=list)

    kpss_type: str | None = None
    min_kpss_score: float | None = None
    yds_requirement: str | None = None
    quota: int | None = None

    summary_json: dict[str, Any] = Field(default_factory=dict)
    raw_text: str = ""

    def to_db_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "institution": self.institution,
            "source": self.source,
            "source_url": self.source_url,
            "pdf_url": self.pdf_url,
            "content_hash": self.content_hash,
            "publish_date": self.publish_date.isoformat(),
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "is_active": self.is_active,
            "is_ce_eligible": self.is_ce_eligible,
            "is_shared_pool": self.is_shared_pool,
            "requires_experience": self.requires_experience,
            "category_tag": self.category_tag,
            "tags": self.tags,
            "kpss_type": self.kpss_type,
            "min_kpss_score": self.min_kpss_score,
            "yds_requirement": self.yds_requirement,
            "quota": self.quota,
            "summary_json": self.summary_json,
            "raw_text": self.raw_text[:50000] if self.raw_text else "",
        }
