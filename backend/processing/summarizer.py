import json
import logging
import re
from typing import Any

import httpx

from config import settings
from models import RawIlan
from processing.classifier import ClassificationResult
from processing.dedup import tr_lower

logger = logging.getLogger(__name__)


def _detect_application_method(text: str) -> str:
    lowered = tr_lower(text)
    if "kariyer kapısı" in lowered or "isealimkariyerkapisi" in lowered:
        return "e-Devlet / Kariyer Kapısı üzerinden online"
    if "ösym" in lowered and "ais" in lowered:
        return "ÖSYM AİS üzerinden tercih"
    if "işkur" in lowered or "esube.iskur" in lowered:
        return "İŞKUR e-Şube / ALO 170 üzerinden"
    if "e-devlet" in lowered:
        return "e-Devlet üzerinden online"
    if "şahsen" in lowered or "posta" in lowered:
        return "Şahsen veya posta yoluyla"
    return "İlan metninde belirtilen kurum portalı üzerinden"


def _detect_exam_info(text: str, tags: list[str]) -> str:
    lowered = tr_lower(text)
    if "Mülakatsız" in tags:
        return "Mülakatsız (KPSS puan sıralamasına göre yerleştirme)"
    has_written = bool(re.search(r"yazılı\s+sınav|test\s+usulü", lowered))
    has_oral = bool(re.search(r"sözlü\s+sınav|mülakat", lowered))
    if has_written and has_oral:
        return "Yazılı sınav + Sözlü mülakat"
    if has_oral:
        return "Sözlü sınav / Mülakat"
    if has_written:
        return "Yazılı sınav"
    return "İlan detayında belirtilmektedir"


def build_rule_based_summary(raw: RawIlan, cls: ClassificationResult) -> dict[str, Any]:
    kpss_str = "Belirtilmemiş"
    if cls.kpss_type and cls.min_kpss_score:
        kpss_str = f"KPSS {cls.kpss_type} - En az {cls.min_kpss_score:g}"
    elif cls.kpss_type:
        kpss_str = f"KPSS {cls.kpss_type}"
    elif cls.min_kpss_score:
        kpss_str = f"En az {cls.min_kpss_score:g} KPSS"

    pub_str = raw.publish_date.strftime("%d.%m.%Y")
    dead_str = raw.deadline.strftime("%d.%m.%Y") if raw.deadline else "Belirtilmemiş"

    notes: list[str] = []
    if cls.is_ce_eligible and not cls.is_shared_pool:
        notes.append("Bilgisayar Mühendisliği (4531) doğrudan kapsamda.")
    elif cls.is_ce_eligible and cls.is_shared_pool:
        notes.append("Ortak havuz ilanı (Bilgisayar Mühendisliği başvurabilir).")

    if cls.requires_experience:
        notes.append("Mesleki deneyim / tecrübe şartı aranmaktadır.")
    else:
        notes.append("Yeni mezun / deneyimsiz adaylar başvurabilir.")

    return {
        "kurum": raw.institution,
        "kadro": raw.title,
        "kontenjan": cls.quota,
        "kpss_sarti": kpss_str,
        "yds_sarti": cls.yds_requirement or "Belirtilmemiş / Yok",
        "deneyim_durumu": "Deneyim isteniyor (SBP / Tecrübeli)" if cls.requires_experience else "Deneyim aranmıyor (0 yıl)",
        "basvuru_sekli": _detect_application_method(raw.raw_text),
        "basvuru_tarihleri": f"{pub_str} - {dead_str}",
        "sinav_mulakat": _detect_exam_info(raw.raw_text, cls.tags),
        "notlar": notes,
    }


def summarize_ilan(raw: RawIlan, cls: ClassificationResult) -> dict[str, Any]:
    """
    Önce kural tabanlı hızlı özet üretir.
    Eğer LLM_API_KEY tanımlıysa ve ilan PC Müh. için uygunsa LLM ile zenginleştirir.
    """
    base_summary = build_rule_based_summary(raw, cls)

    if not settings.llm_api_key or not cls.is_ce_eligible or len(raw.raw_text.strip()) < 100:
        return base_summary

    try:
        prompt = (
            "Aşağıdaki kamu personel ilanını Türkçe ve kısa madde madde JSON olarak özetle. "
            "Sadece geçerli JSON döndür. Anahtarlar: "
            "kurum, kadro, kontenjan (int veya null), kpss_sarti, yds_sarti, "
            "deneyim_durumu, basvuru_sekli, basvuru_tarihleri, sinav_mulakat, notlar (string listesi).\n\n"
            f"Başlık: {raw.title}\nKurum: {raw.institution}\nMetin:\n{raw.raw_text[:6000]}"
        )
        with httpx.Client(timeout=20) as client:
            resp = client.post(
                f"{settings.llm_api_base.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                json={
                    "model": settings.llm_model,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": "Kamu ilan özetleyici asistansın. Sadece JSON döndür."},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.1,
                },
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            if isinstance(parsed, dict) and "kurum" in parsed:
                return {**base_summary, **parsed}
    except Exception as exc:
        logger.warning("LLM özetleme başarısız, kural tabanlı özet kullanıldı: %s", exc)

    return base_summary
