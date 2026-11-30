import hashlib
import re
from datetime import date, datetime


TR_LOWER_MAP = str.maketrans({
    "İ": "i",
    "I": "ı",
    "Ş": "ş",
    "Ğ": "ğ",
    "Ü": "ü",
    "Ö": "ö",
    "Ç": "ç",
})

TR_ASCII_MAP = str.maketrans({
    "ı": "i",
    "ş": "s",
    "ğ": "g",
    "ü": "u",
    "ö": "o",
    "ç": "c",
})

TURKISH_MONTHS = {
    "ocak": 1,
    "şubat": 2,
    "subat": 2,
    "mart": 3,
    "nisan": 4,
    "mayıs": 5,
    "mayis": 5,
    "haziran": 6,
    "temmuz": 7,
    "ağustos": 8,
    "agustos": 8,
    "eylül": 9,
    "eylul": 9,
    "ekim": 10,
    "kasım": 11,
    "kasim": 11,
    "aralık": 12,
    "aralik": 12,
}


def tr_lower(text: str) -> str:
    return text.translate(TR_LOWER_MAP).lower()


def normalize_for_hash(text: str) -> str:
    text = tr_lower(text).translate(TR_ASCII_MAP)
    text = re.sub(r"[^a-z0-9]+", " ", text).strip()
    return text


def compute_content_hash(institution: str, title: str, deadline: date | None) -> str:
    """Farklı kaynaklardan (ör. SBB + Memurlar.net) gelen aynı ilanı yakalamak için hash."""
    norm_inst = normalize_for_hash(institution)
    norm_title = normalize_for_hash(title)
    deadline_str = deadline.isoformat() if deadline else "none"
    payload = f"{norm_inst}|{norm_title}|{deadline_str}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def parse_turkish_date(text: str | None) -> date | None:
    """'24.11.2026', '24/11/2026', '2026-11-24', '24 Kasım 2026' biçimlerini parse eder."""
    if not text:
        return None
    cleaned = text.strip()

    # DD.MM.YYYY veya DD/MM/YYYY
    m = re.search(r"(\d{1,2})[./-](\d{1,2})[./-](\d{4})", cleaned)
    if m:
        day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            return date(year, month, day)
        except ValueError:
            pass

    # YYYY-MM-DD
    m_iso = re.search(r"(\d{4})-(\d{2})-(\d{2})", cleaned)
    if m_iso:
        try:
            return datetime.strptime(m_iso.group(0), "%Y-%m-%d").date()
        except ValueError:
            pass

    # DD Ay YYYY (ör: 24 Kasım 2026)
    lowered = tr_lower(cleaned)
    m_tr = re.search(
        r"(\d{1,2})\s+([a-zçğıöşü]+)\s+(\d{4})",
        lowered,
    )
    if m_tr:
        day = int(m_tr.group(1))
        month_name = m_tr.group(2)
        year = int(m_tr.group(3))
        month = TURKISH_MONTHS.get(month_name)
        if month:
            try:
                return date(year, month, day)
            except ValueError:
                pass

    return None
