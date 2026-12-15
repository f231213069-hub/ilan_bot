import re
from dataclasses import dataclass, field
from datetime import date

from models import RawIlan
from processing.dedup import TR_ASCII_MAP, tr_lower

NON_CIVIL_SERVICE_SOURCES = {
    "iskur_kurum_disi", "belediyeler", "kamu_bankalari", "tubitak_savunma", "yok_akademik",
}
WORKER_TITLE = re.compile(r"\bisci(?:si|ler(?:i)?|lik|nin|ye|yi|den|leri[nm]e)?\b|\b4\s*/\s*d\b")
OTHER_EMPLOYMENT_TITLE = re.compile(
    r"\b(?:ogretim\s+(?:uyesi|elemani|gorevlisi)|arastirma\s+gorevlisi|"
    r"uzman\s+erbas|sozlesmeli\s+er)\b"
)
WORKER_RECRUITMENT = re.compile(
    r"\bisci(?:si)?\s+(?:statusunde\s+(?:\d+\s+)?(?:personel\s+)?)?"
    r"(?:alim(?:i|ina|inda|inin)?|alinacak(?:tir)?|alacaktir)\b"
)
LABOR_CONTRACT_RECRUITMENT = re.compile(
    r"\b4857\s+sayili\s+(?:is\s+)?kanun(?:u['’]?na|a)\s+(?:gore|tabi)\b\s*\)?\s*"
    r"(?:belirsiz\s+sureli\s+)?(?:is\s+(?:sozlesmesi|akdi)\s+yapil|personel\s+istihdam\s+edil)"
)


def is_non_civil_service_ilan(source: str, title: str, raw_text: str = "") -> bool:
    if source in NON_CIVIL_SERVICE_SOURCES or title.strip() == "404":
        return True

    normalized_title = tr_lower(title).translate(TR_ASCII_MAP)
    if WORKER_TITLE.search(normalized_title) or OTHER_EMPLOYMENT_TITLE.search(normalized_title):
        return True

    # Kurumun işçi kadrolarından söz etmesi tek başına işçi alımı anlamına gelmez.
    normalized_text = tr_lower(raw_text).translate(TR_ASCII_MAP)
    return bool(WORKER_RECRUITMENT.search(normalized_text) or LABOR_CONTRACT_RECRUITMENT.search(normalized_text))

# SADECE Lisans Bilgisayar Mühendisliği (4531), Yazılım Mühendisliği (4533) ve SBP
# (Önlisans Bilgisayar Programcılığı / Teknolojisi / Operatörlüğü kesinlikle eşleşmez!)
DIRECT_CE_PATTERNS = [
    r"\b4531\b",
    r"\b4533\b",
    r"bilgisayar\s+mühendis",
    r"yazılım\s+mühendis",
    r"bilgisayar\s+ve\s+yazılım\s+mühendis",
    r"yazılım\s+ve\s+bilgisayar\s+mühendis",
    r"bilgisayar\s*/\s*yazılım\s+mühendis",
    r"mühendis\s*\(\s*bilgisayar",
    r"bilgisayar\s+müh\.",
    r"yazılım\s+müh\.",
    r"sözleşmeli\s+bilişim\s+personeli",
    r"\bbilgisayar\s*(?:,|ve|veya|/)\s*(?:yazılım|adli\s+bilişim|yapay\s+zek[aâ]|bilişim\s+sistemleri|elektrik|elektronik|endüstri|makine|kontrol|siber\s+güvenlik|ilanda\s+(?:sayılan|belirtilen|tek\s+tek\s+sayılan))[^.;]{0,180}müh",
    r"(?:elektrik(?:-elektronik)?|elektronik|endüstri|yazılım|bilişim\s+sistemleri)\s*(?:,|ve|veya|/)\s*bilgisayar[^.;]{0,100}müh",
    r"bilgisayar-bilişim-yapay\s+zek[aâ]",
    r"dört\s+yıllık\s+bilgisayar",
]

# SADECE 4001 Nitelik Kodu veya Mühendislik Fakültesi ortak havuzu
SHARED_POOL_PATTERNS = [
    r"\b4001\b",
    r"herhangi\s+bir\s+lisans\s+programından\s+mezun",
    r"tüm\s+mühendislik\s+(?:bölümleri|fakülteleri|programları|dalları)",
    r"herhangi\s+bir\s+mühendislik\s+(?:bölümünden|programından|fakültesinden)",
    r"mühendislik\s+(?:veya\s+mimarlık\s+)?fakültes(?:i|inden)\s+mezun",
    r"mühendislik\s+fakültesi\s+ortak\s+havuz",
    r"ortak\s+havuz\s*·?\s*tüm\s+mühendislikler",
    r"ortak\s+havuz\s*\(\s*mühendislik\s+fakültesi\s*\)",
    r"fen\s+ve\s+mühendislik\s+bilimleri",
]

# Deneyim şartı sinyalleri (etiketleme / özet için bilgi amaçlı tutulur)
EXPERIENCE_PATTERNS = [
    r"sözleşmeli\s+bilişim\s+personeli",
    r"en\s+az\s+\d+\s*(?:\([a-zçğıöşü]+\))?\s*yıl\s+(?:mesleki\s+)?(?:tecrübe|deneyim|çalışmış)",
    r"en\s+az\s+(?:iki|üç|dört|beş|altı|yedi|sekiz)\s+yıl\s+(?:mesleki\s+)?(?:tecrübe|deneyim)",
    r"büyük\s+ölçekli\s+bilgi\s+işlem\s+birimlerinde",
    r"375\s+sayılı\s+kanun\s+hükmünde\s+kararnamenin\s+ek\s+6",
]

BANK_DEFENSE_KEYWORDS = [
    "ziraat", "halkbank", "vakıfbank", "vakifbank", "tcmb", "merkez bankası",
    "aselsan", "havelsan", "tusaş", "tusas", "roketsan", "stm", "tübitak", "tubitak",
    "vizyonergenc", "savunma sanayii",
]

# Resmi kurum web adreslerini metinden yakalamak için regex
OFFICIAL_URL_REGEX = re.compile(
    r"(?:https?://|www\.)[a-zA-Z0-9._-]+\.(?:gov|edu|bel|org|tsk|pol)\.tr(?:/[a-zA-Z0-9._/?=&%#-]*)?",
    flags=re.IGNORECASE,
)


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
    official_url: str | None = None
    application_url: str | None = None


def _any_match(patterns: list[str], text: str) -> bool:
    return any(re.search(p, text, flags=re.IGNORECASE) for p in patterns)


def clean_institution_name(title: str, fallback: str = "") -> str:
    """'Gelir İdaresi Başkanlığı 138 Sözleşmeli Personel Alacak' -> 'Gelir İdaresi Başkanlığı'."""
    t = title.strip()
    # İlk sayı veya alım kelimesinden öncesini kurum adı olarak al
    m = re.split(
        r"\s+(?:\d[\d.]*\s+|sözleşmeli\b|kadrolu\b|personel\b|memur\b|işçi\b|uzman\b|müfettiş\b|öğretim\b|araştırma\b)",
        t,
        maxsplit=1,
        flags=re.IGNORECASE,
    )
    candidate = m[0].strip(" -–:.,") if m else ""
    if len(candidate) >= 3:
        return candidate[:150]
    return (fallback or t[:80]).strip()


def extract_official_links(raw_text: str, source_url: str, pdf_url: str | None = None) -> tuple[str | None, str | None]:
    """
    İlan metninden:
    1) Doğrudan resmi kurum duyuru linkini (.gov.tr / .edu.tr / .bel.tr)
    2) Başvuru portalı linkini (Kariyer Kapısı / e-Devlet / İŞKUR)
    çıkarır. Böylece kullanıcı memurlar.net gibi reklamlı sitelere yönlendirilmez.
    """
    # Eğer kaynağın kendisi zaten resmi siteyse (.gov.tr, .edu.tr, .bel.tr)
    if re.search(r"\.(?:gov|edu|bel)\.tr", source_url, flags=re.IGNORECASE):
        official = pdf_url or source_url
    else:
        official = pdf_url

    found_urls: list[str] = []
    for match in OFFICIAL_URL_REGEX.finditer(raw_text or ""):
        u = match.group(0).rstrip(".,;:)")
        if not u.lower().startswith("http"):
            u = f"https://{u}"
        if u not in found_urls:
            found_urls.append(u)

    app_url: str | None = None
    inst_url: str | None = None

    for u in found_urls:
        low = u.lower()
        if "kariyerkapisi" in low or "isealimkariyerkapisi" in low:
            app_url = app_url or "https://isealimkariyerkapisi.cbiko.gov.tr"
        elif "turkiye.gov.tr" in low:
            app_url = app_url or u
        elif "iskur.gov.tr" in low:
            app_url = app_url or u
        elif "osym.gov.tr" in low:
            inst_url = inst_url or u
            app_url = app_url or "https://ais.osym.gov.tr"
        else:
            inst_url = inst_url or u

    if not app_url and ("kariyer kapısı" in tr_lower(raw_text or "")):
        app_url = "https://isealimkariyerkapisi.cbiko.gov.tr"

    best_official = inst_url or official or app_url
    return best_official, app_url


def _extract_kpss(text: str) -> tuple[str | None, float | None]:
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
    for target in (title, text[:1200]):
        m = re.search(
            r"\b(\d{1,4}(?:\.\d{3})?)\s*(?:adet\s+)?(?:kişi|personel|memur|mühendis|uzman|müfettiş|yardımcı|bilişim|işçi|kadro|pozisyon|stajyer|kaymakam)",
            target,
            flags=re.IGNORECASE,
        )
        if m:
            val = int(m.group(1).replace(".", ""))
            if 1 <= val <= 50000:
                return val
    return None


def classify_ilan(raw: RawIlan) -> ClassificationResult:
    """
    Yalnızca Lisans Bilgisayar Mühendisliği (4531), Yazılım Mühendisliği (4533),
    Sözleşmeli Bilişim Personeli (SBP) ve 4001 nitelik kodlu ilanları PC Müh. olarak işaretler.
    Önlisans (Bilgisayar Programcılığı / Teknolojisi / Operatörlüğü) ilanlarını kesinlikle dışlar.
    """
    combined = tr_lower(f"{raw.institution}\n{raw.title}\n{raw.raw_text}")
    title_lower = tr_lower(raw.title)
    inst_lower = tr_lower(raw.institution)

    direct_ce = _any_match(DIRECT_CE_PATTERNS, combined)
    shared_pool_4001 = _any_match(SHARED_POOL_PATTERNS, combined)

    # Akademik (Öğretim Görevlisi / Araştırma Görevlisi / ALES-YL) ilanlarını PC Müh. kamu alımı sekmesine alma
    is_akademik_ilan = bool(
        re.search(
            r"öğretim\s+görevlisi|araştırma\s+görevlisi|öğretim\s+üyesi|öğretim\s+elemanı|doktor\s+öğretim|profesör|doçent",
            combined,
        )
    ) or raw.source == "yok_akademik"

    if is_akademik_ilan:
        is_ce_eligible = False
        is_shared_pool = False
    elif direct_ce:
        is_ce_eligible = True
        is_shared_pool = False
    elif shared_pool_4001:
        is_ce_eligible = True
        is_shared_pool = True
    else:
        is_ce_eligible = False
        is_shared_pool = False

    requires_experience = _any_match(EXPERIENCE_PATTERNS, combined)

    tags: list[str] = []
    is_sbp = bool(re.search(r"sözleşmeli\s+bilişim\s+personeli", combined))
    is_uzman_yrd = bool(re.search(r"uzman\s+yardımcı|müfettiş\s+yardımcı|denetçi\s+yardımcı|kontrolör", combined))
    is_merkezi = bool(re.search(r"merkezi\s+yerleştirme|kpss-202\d/\d|ösym\s+tercih", combined)) or raw.source == "osym"
    is_akademik = bool(re.search(r"öğretim\s+görevlisi|araştırma\s+görevlisi|doktor\s+öğretim|profesör|doçent", combined)) or raw.source == "yok_akademik"
    is_bank_def = any(kw in inst_lower or kw in title_lower for kw in BANK_DEFENSE_KEYWORDS)

    if is_sbp:
        category_tag = "SBP"
        tags.append("SBP")
    elif shared_pool_4001 and not direct_ce:
        category_tag = "4001"
        tags.append("4001")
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

    if direct_ce and not is_sbp:
        tags.append("4531 / Müh.")
    if is_shared_pool and "4001" not in tags:
        tags.append("4001")

    if re.search(r"sözlü\s+sınav|mülakat\s+yapılacak|sözlü\s+mülakat|uygulamalı\s+ve\s+sözlü", combined):
        tags.append("Mülakatlı")
    elif re.search(r"mülakat\s+yapılmaksızın|sözlü\s+sınav\s+yapılmaksızın|kpss\s+puan\s+sıralamasına\s+göre", combined) or is_merkezi:
        tags.append("Mülakatsız")

    if re.search(r"\b4/b\b|sözleşmeli\s+personel", combined) and "SBP" not in tags:
        tags.append("4/B")
    elif re.search(r"\b4/a\b|kadrolu\s+memur", combined):
        tags.append("4/A")
    elif re.search(r"sürekli\s+işçi|kamu\s+işçi", combined):
        tags.append("İşçi")

    kpss_type, min_kpss_score = _extract_kpss(combined)
    yds_requirement = _extract_yds(combined)
    quota = _extract_quota(title_lower, combined)
    official_url, app_url = extract_official_links(raw.raw_text, raw.source_url, raw.pdf_url)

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
        official_url=official_url,
        application_url=app_url,
    )


def compute_is_active(deadline: date | None, today: date | None = None) -> bool:
    if deadline is None:
        return True
    ref = today or date.today()
    return deadline >= ref
