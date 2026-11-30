import re
from dataclasses import dataclass, field
from datetime import date

from models import RawIlan
from processing.dedup import tr_lower

# Doğrudan Bilgisayar Mühendisliği (4531) sinyalleri
DIRECT_CE_PATTERNS = [
    r"\b4531\b",
    r"bilgisayar\s+mühendis",
    r"bilgisayar\s+ve\s+yazılım\s+mühendis",
    r"bilgisayar\s*/\s*yazılım",
    r"yazılım\s+ve\s+bilgisayar\s+mühendis",
    r"sözleşmeli\s+bilişim\s+personeli",
    r"\bsbp\b",
    r"bilişim\s+uzman",
    r"sistem\s+çözümleyici",
    r"programcı",
    r"çözümleyici",
]

# Bilgisayar Mühendislerini de kapsayan GERÇEK Ortak Havuz sinyalleri
# (Not: Uzman Yrd., Müfettiş Yrd., Kontrolör, Kaymakam tek başına ortak havuz DEĞİLDİR;
#  çoğu yalnızca İİBF/Hukuk/SBF mezunlarını alır.)
SHARED_POOL_PATTERNS = [
    r"\b4001\b",
    r"herhangi\s+bir\s+lisans\s+program",
    r"tüm\s+lisans\s+(?:bölüm|program)",
    r"mühendislik\s+fakültelerinin\s+(?:herhangi|tüm|ilgili)",
    r"mühendislik\s+fakültesi\s+mezun",
    r"mühendislik\s+bölümlerinden\s+mezun",
]

# Sadece başka bölümlere (İİBF/Hukuk/Sağlık/Öğretmenlik/İnşaat vb.) özel ilan sinyalleri
EXCLUSION_ONLY_PATTERNS = [
    r"sadece\s+hukuk\s+fakültesi",
    r"yalnızca\s+hukuk",
    r"tıp\s+fakültesi\s+mezunu",
    r"hemşirelik\s+bölümü",
    r"eczacılık\s+fakültesi",
    r"diş\s+hekimliği",
    r"veteriner\s+fakültesi",
    r"stajyer\s+hazine\s+kontrolör",
    r"kaymakam\s+aday",
]

# Deneyim şartı sinyalleri (SBP veya 2+ yıl mesleki tecrübe)
EXPERIENCE_PATTERNS = [
    r"sözleşmeli\s+bilişim\s+personeli",
    r"\bsbp\b",
    r"en\s+az\s+\d+\s*(?:\([a-zçğıöşü]+\))?\s*yıl\s+(?:mesleki\s+)?(?:tecrübe|deneyim|çalışmış)",
    r"en\s+az\s+(?:iki|üç|dört|beş|altı|yedi|sekiz)\s+yıl\s+(?:mesleki\s+)?(?:tecrübe|deneyim)",
    r"\b[2-9]\s*-\s*\d+\s*yıl\s+(?:mesleki\s+)?(?:tecrübe|deneyim)",
    r"mesleki\s+tecrübe\s+şartı",
    r"büyük\s+ölçekli\s+bilgi\s+işlem\s+birimlerinde",
    r"375\s+sayılı\s+kanun\s+hükmünde\s+kararnamenin\s+ek\s+6",
]

# Kurum / Kaynak bazlı Banka & Savunma sinyalleri
BANK_DEFENSE_KEYWORDS = [
    "ziraat", "halkbank", "vakıfbank", "vakifbank", "tcmb", "merkez bankası",
    "aselsan", "havelsan", "tusaş", "tusas", "roketsan", "stm", "tübitak", "tubitak",
    "vizyonergenc", "savunma sanayii",
]


@dataclass
class ClassificationResult:
    is_ce_eligible: bool = False
    is_shared_pool: bool = False
    requires_experience: bool = False
    category_tag: str = "Diger"
    tags: list[str] = field(default_factory=list)
    kpss_type: str | None = None
    min_kpss_score: float | None = None
    yds_requirement: str | None = None
    quota: int | None = None


def _any_match(patterns: list[str], text: str) -> bool:
    return any(re.search(p, text, flags=re.IGNORECASE) for p in patterns)


def _extract_kpss(text: str) -> tuple[str | None, float | None]:
    # Ör: KPSS P3 puan türünden en az 70, KPSSP3 75, P1-P2-P3 80 puan
    kpss_type = None
    min_score = None

    m_type = re.search(r"\bkpss\s*-?\s*(p\d{1,3})\b", text, flags=re.IGNORECASE)
    if not m_type:
        m_type = re.search(r"\b(p3|p1|p2|p4|p48|p93|p94)\b", text, flags=re.IGNORECASE)
    if m_type:
        kpss_type = m_type.group(1).upper()

    m_score = re.search(
        r"(?:en\s+az|taban|asgari|baraj)[^0-9]{0,25}(\d{2}(?:[.,]\d{1,2})?)\s*(?:ve\s+üzeri|puan)?",
        text,
        flags=re.IGNORECASE,
    )
    if not m_score and kpss_type:
        m_score = re.search(
            rf"{kpss_type}[^0-9]{{0,30}}(\d{{2}}(?:[.,]\d{{1,2}})?)\s*(?:puan|ve\s+üzeri)",
            text,
            flags=re.IGNORECASE,
        )
    if m_score:
        val = float(m_score.group(1).replace(",", "."))
        if 50.0 <= val <= 100.0:
            min_score = val

    if not kpss_type and "kpss şartı aranmaksızın" in text:
        kpss_type = "KPSS Şartsız"

    return kpss_type, min_score


def _extract_yds(text: str) -> str | None:
    if re.search(r"yds\s+şartı\s+aranma", text):
        return "YDS Yok"

    m_level = re.search(r"\b(?:e-?yds|yds|yökdil)[^a-z0-9]{0,25}([a-e])\s+düzey", text, flags=re.IGNORECASE)
    m_score = re.search(r"\b(?:e-?yds|yds|yökdil)[^0-9]{0,25}(\d{2})\b", text, flags=re.IGNORECASE)

    if m_score and m_level:
        return f"YDS {m_score.group(1)} ({m_level.group(1).upper()})"
    if m_score:
        return f"YDS {m_score.group(1)}+"
    if m_level:
        return f"YDS ({m_level.group(1).upper()} Düzeyi)"
    if re.search(r"\b(?:e-?yds|yds|yabancı\s+dil\s+sınavı)\b", text):
        return "YDS Şartlı"
    return None


def _extract_quota(title: str, text: str) -> int | None:
    # Önce başlıkta ara: "25 Uzman Yardımcısı", "120 Personel Alımı"
    for target in (title, text[:1200]):
        m = re.search(
            r"\b(\d{1,4})\s*(?:adet\s+)?(?:kişi|personel|memur|mühendis|uzman|yardımcı|bilişim|işçi|kadro|pozisyon)",
            target,
            flags=re.IGNORECASE,
        )
        if m:
            val = int(m.group(1))
            if 1 <= val <= 50000:
                return val
    return None


def classify_ilan(raw: RawIlan) -> ClassificationResult:
    """Ham ilanı Bilgisayar Mühendisliği (4531), deneyim ve etiket kurallarına göre sınıflandırır."""
    combined = tr_lower(f"{raw.institution}\n{raw.title}\n{raw.raw_text}")
    title_lower = tr_lower(raw.title)
    inst_lower = tr_lower(raw.institution)

    direct_ce = _any_match(DIRECT_CE_PATTERNS, combined)
    shared_pool = _any_match(SHARED_POOL_PATTERNS, combined)
    excluded_only = _any_match(EXCLUSION_ONLY_PATTERNS, combined)

    if direct_ce:
        is_ce_eligible = True
        is_shared_pool = False
    elif shared_pool and not excluded_only:
        is_ce_eligible = True
        is_shared_pool = True
    else:
        is_ce_eligible = False
        is_shared_pool = False

    requires_experience = _any_match(EXPERIENCE_PATTERNS, combined)

    # Etiketler ve Ana Kategori
    tags: list[str] = []
    category_tag = "Diger"

    is_sbp = bool(re.search(r"sözleşmeli\s+bilişim\s+personeli|\bsbp\b", combined))
    is_uzman_yrd = bool(re.search(r"uzman\s+yardımcı|müfettiş\s+yardımcı|denetçi\s+yardımcı|kontrolör\s+yardımcı", combined))
    is_merkezi = bool(re.search(r"merkezi\s+yerleştirme|kpss-202\d/\d|ösym\s+tercih", combined)) or raw.source == "osym"
    is_akademik = bool(re.search(r"öğretim\s+görevlisi|araştırma\s+görevlisi|doktor\s+öğretim|profesör|doçent", combined)) or raw.source == "yok_akademik"
    is_bank_def = any(kw in inst_lower or kw in title_lower for kw in BANK_DEFENSE_KEYWORDS)

    if is_sbp:
        category_tag = "SBP"
        tags.append("SBP")
    elif is_uzman_yrd:
        category_tag = "Uzman Yrd."
        tags.append("Uzman Yrd.")
    elif is_merkezi:
        category_tag = "Merkezi"
        tags.append("Merkezi")
    elif is_akademik:
        category_tag = "Akademik"
        tags.append("Akademik")
    elif is_bank_def:
        category_tag = "Banka/Savunma"
        tags.append("Banka/Savunma")
    else:
        category_tag = "Açıktan"
        tags.append("Açıktan")

    if is_shared_pool:
        tags.append("Ortak Havuz")

    # Mülakatlı / Mülakatsız ayrımı
    if re.search(r"sözlü\s+sınav|mülakat\s+yapılacak|sözlü\s+mülakat|uygulamalı\s+ve\s+sözlü", combined):
        tags.append("Mülakatlı")
    elif re.search(r"mülakat\s+yapılmaksızın|sözlü\s+sınav\s+yapılmaksızın|kpss\s+puan\s+sıralamasına\s+göre", combined) or is_merkezi:
        tags.append("Mülakatsız")

    # 4/A - 4/B - İşçi
    if re.search(r"\b4/b\b|sözleşmeli\s+personel", combined) and "SBP" not in tags:
        tags.append("4/B")
    elif re.search(r"\b4/a\b|kadrolu\s+memur", combined):
        tags.append("4/A")
    elif re.search(r"sürekli\s+işçi|kamu\s+işçi", combined):
        tags.append("İşçi")

    kpss_type, min_kpss_score = _extract_kpss(combined)
    yds_requirement = _extract_yds(combined)
    quota = _extract_quota(title_lower, combined)

    return ClassificationResult(
        is_ce_eligible=is_ce_eligible,
        is_shared_pool=is_shared_pool,
        requires_experience=requires_experience,
        category_tag=category_tag,
        tags=list(dict.fromkeys(tags)),
        kpss_type=kpss_type,
        min_kpss_score=min_kpss_score,
        yds_requirement=yds_requirement,
        quota=quota,
    )


def compute_is_active(deadline: date | None, today: date | None = None) -> bool:
    if deadline is None:
        return True
    ref = today or date.today()
    return deadline >= ref
