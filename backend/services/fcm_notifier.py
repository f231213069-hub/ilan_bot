import json
import logging
import os
from typing import Any

import firebase_admin
from firebase_admin import credentials, messaging

from config import settings

logger = logging.getLogger(__name__)

_firebase_initialized = False


def _ensure_firebase() -> bool:
    global _firebase_initialized
    if _firebase_initialized:
        return True

    raw_cred = settings.firebase_credentials_json.strip()
    if not raw_cred:
        return False

    try:
        if os.path.isfile(raw_cred):
            cred = credentials.Certificate(raw_cred)
        else:
            cred = credentials.Certificate(json.loads(raw_cred))
        firebase_admin.initialize_app(cred)
        _firebase_initialized = True
        return True
    except Exception as exc:
        logger.warning("Firebase başlatılamadı (bildirimler atlanacak): %s", exc)
        return False


def notify_new_ce_ilanlar(new_rows: list[dict[str, Any]]) -> list[str]:
    """Yeni eklenen Bilgisayar Mühendisliği ilanları için FCM topic bildirimi gönderir."""
    ce_rows = [r for r in new_rows if r.get("is_ce_eligible")]
    if not ce_rows:
        return []

    if not _ensure_firebase():
        logger.info("FCM yapılandırılmamış; %d yeni PC Müh. ilanı için bildirim atlandı.", len(ce_rows))
        return []

    notified_ids: list[str] = []
    if len(ce_rows) == 1:
        row = ce_rows[0]
        exp_label = "Deneyimli (SBP)" if row.get("requires_experience") else "Deneyimsiz"
        title = f"Yeni PC Müh. İlanı ({exp_label})"
        body = f"{row['institution']} - {row['title']}"
        data = {"ilan_id": str(row.get("id", "")), "type": "single_ilan"}
    else:
        no_exp = sum(1 for r in ce_rows if not r.get("requires_experience"))
        exp = len(ce_rows) - no_exp
        title = f"{len(ce_rows)} Yeni Bilgisayar Müh. İlanı!"
        body = f"{no_exp} deneyimsiz, {exp} deneyimli yeni kamu ilanı eklendi."
        data = {"type": "batch_ilan", "count": str(len(ce_rows))}

    try:
        msg = messaging.Message(
            notification=messaging.Notification(title=title, body=body[:240]),
            data=data,
            topic=settings.fcm_topic_ce_alerts,
        )
        msg_id = messaging.send(msg)
        logger.info("FCM bildirimi gönderildi (%s): %s", msg_id, title)
        notified_ids = [str(r["id"]) for r in ce_rows if r.get("id")]
    except Exception as exc:
        logger.error("FCM bildirimi gönderilemedi: %s", exc)

    return notified_ids
