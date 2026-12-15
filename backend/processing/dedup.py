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


_INST_ALIASES = {
    "sgk": "sosyal guvenlik kurumu",
    "tika": "turk isbirligi ve koordinasyon ajansi",
    "ssb": "savunma sanayii",
    "tcmb": "turkiye cumhuriyet merkez bankasi",
    "suen": "turkiye su enstitusu",
    "dika": "dicle kalkinma ajansi",
    "kuzka": "kuzey anadolu kalkinma ajansi",
    "bddk": "bankacilik duzenleme ve denetleme kurumu",
    "tmsf": "tasarruf mevduati sigorta fonu",
    "myk": "mesleki yeterlilik kurumu",
    "yok": "yuksekogretim kurulu",
}

_INST_STRIP_SUFFIXES = (
    "baskanligindan",
    "baskanligi",
    "genel mudurlugunden",
    "genel mudurlugu",
    "rektorlugunden",
    "rektorlugu",
    "mudurlugu",
    "komutanligi",
    "idaresi",
)

SOURCE_PRIORITY = {
    "resmigazete": 100,
    "kamuilan_sbb": 95,
    "kariyer_kapisi": 90,
    "osym": 90,
    "kamu_bankalari": 80,
    "tubitak_savunma": 80,
    "iskur_kurum_disi": 75,
    "belediyeler": 75,
    "yok_akademik": 70,
    "memurlar_net": 50,
}


def canonical_institution(institution: str) -> str:
    """Farklı kaynaklardaki kurum adlarını ortak bir anahtara indirger."""
    cleaned = re.sub(r"\([^)]*\)", " ", institution or "")
    norm = normalize_for_hash(cleaned)
    norm = re.sub(r"^t c\s+", "", norm)
    norm = re.sub(r"\bbelediye baskanligi\b", "belediyesi", norm)
    if norm in _INST_ALIASES:
        norm = _INST_ALIASES[norm]
    for suffix in _INST_STRIP_SUFFIXES:
        if norm.endswith(" " + suffix):
            norm = norm[: -(len(suffix) + 1)].strip()
    return norm


def _institutions_match(inst_a: str, inst_b: str) -> bool:
    ca = canonical_institution(inst_a)
    cb = canonical_institution(inst_b)
    if not ca or not cb:
        return False
    if ca == cb:
        return True
    shorter, longer = (ca, cb) if len(ca) <= len(cb) else (cb, ca)
    return len(shorter) >= 8 and longer.startswith(shorter)


def _to_date(val: date | str | None) -> date | None:
    if val is None:
        return None
    if isinstance(val, date):
        return val
    try:
        return date.fromisoformat(str(val)[:10])
    except ValueError:
        return parse_turkish_date(str(val))


def _title_tokens(text: str) -> set[str]:
    stop = {
        "alacak", "alicak", "alimi", "alim", "ilani", "ilan", "personel", "sozlesmeli",
        "adet", "kisi", "baskanligi", "bakanligi", "genel", "mudurlugu", "ve", "ile",
        "ocak", "subat", "mart", "nisan", "mayis", "haziran", "temmuz", "agustos",
        "eylul", "ekim", "kasim", "aralik",
    }
    return {t for t in normalize_for_hash(text).split() if len(t) >= 3 and t not in stop}


def are_duplicate_ilanlar(a: dict, b: dict) -> bool:
    """İki ilan kaydının aynı ilana ait mükerrer kayıt olup olmadığını belirler."""
    if a.get("source_url") and a.get("source_url") == b.get("source_url"):
        return True
    if a.get("content_hash") and a.get("content_hash") == b.get("content_hash"):
        return True

    if not _institutions_match(a.get("institution", ""), b.get("institution", "")):
        return False

    dl_a = _to_date(a.get("deadline"))
    dl_b = _to_date(b.get("deadline"))
    pub_a = _to_date(a.get("publish_date"))
    pub_b = _to_date(b.get("publish_date"))

    if dl_a and dl_b:
        if abs((dl_a - dl_b).days) > 4:
            return False
    elif pub_a and pub_b:
        if abs((pub_a - pub_b).days) > 25:
            return False

    same_source = a.get("source") == b.get("source")
    tok_a = _title_tokens(a.get("title", ""))
    tok_b = _title_tokens(b.get("title", ""))
    union = tok_a | tok_b
    jaccard = (len(tok_a & tok_b) / len(union)) if union else 0.0

    if same_source:
        return jaccard >= 0.60

    # Farklı kaynaklar (ör. kamuilan_sbb vs memurlar_net vs resmigazete vs kariyer_kapisi)
    if jaccard >= 0.35:
        return True

    # Aynı kurum + aynı son başvuru penceresi + aynı kontenjan
    qa, qb = a.get("quota"), b.get("quota")
    if qa and qb and qa == qb:
        return True

    # SBP (bilişim personeli) ile genel 4/B personel alımını karıştırma
    cat_a = a.get("category_tag") or ""
    cat_b = b.get("category_tag") or ""
    if (cat_a == "SBP") != (cat_b == "SBP"):
        # İkisi de aynı deadline'a sahip değilse veya farklı kontenjanlıysa farklı ilandır
        if qa and qb and qa != qb:
            return False
        if dl_a and dl_b and dl_a != dl_b:
            return False

    # Aynı kurum + aynı kesin son başvuru tarihi + ikisi de aynı CE sınıfındaysa (farklı kaynak)
    if dl_a and dl_b and dl_a == dl_b and a.get("is_ce_eligible") == b.get("is_ce_eligible"):
        return True

    # Aynı kurum + aynı son başvuru penceresi + ortak rol sinyali
    ta = normalize_for_hash(f"{a.get('title', '')} {(a.get('raw_text') or '')[:400]}")
    tb = normalize_for_hash(f"{b.get('title', '')} {(b.get('raw_text') or '')[:400]}")
    role_groups = (
        ("bilisim", "sbp"),
        ("uzman yardimci",),
        ("mufettis yardimci",),
        ("proje bazli",),
        ("alan uzmani",),
        ("uzman personel",),
        ("veri hazirlama", "vkhi"),
        ("4 b", "sozlesmeli"),
        ("muhendis",),
        ("ogretim", "arastirma gorevlisi"),
    )
    for grp in role_groups:
        if any(k in ta for k in grp) and any(k in tb for k in grp):
            return True

    return False
