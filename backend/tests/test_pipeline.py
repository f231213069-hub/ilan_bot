from datetime import date

import pytest

from models import RawIlan
from processing.classifier import classify_ilan, clean_institution_name, is_non_civil_service_ilan
from processing.dedup import are_duplicate_ilanlar, compute_content_hash, parse_turkish_date
from processing.summarizer import build_rule_based_summary


def test_direct_ce_uzman_yrd_and_official_url():
    raw = RawIlan(
        title="Hazine ve Maliye Bakanlığı 25 Uzman Yardımcısı Alacak",
        institution="Hazine ve Maliye Bakanlığı",
        source="memurlar_net",
        source_url="https://ilan.memurlar.net/ilan/1.html",
        publish_date=date(2026, 11, 10),
        deadline=date(2026, 12, 10),
        raw_text=(
            "Bilgisayar Mühendisliği (4531) ve Yazılım Mühendisliği bölümü mezunları başvurabilir. "
            "KPSS P3 puan türünden en az 75 puan almış olmak. YDS en az C düzeyi (70) puan şartı vardır. "
            "Detaylar https://www.hmb.gov.tr adresinde ve Kariyer Kapısı üzerinde yayınlanmıştır."
        ),
    )
    res = classify_ilan(raw)
    assert res.is_ce_eligible is True
    assert res.is_shared_pool is False
    assert res.official_url == "https://www.hmb.gov.tr"
    assert res.application_url == "https://isealimkariyerkapisi.cbiko.gov.tr"

    summary = build_rule_based_summary(raw, res)
    assert summary["resmi_ilan_url"] == "https://www.hmb.gov.tr"


def test_onlisans_bilgisayar_programciligi_excluded():
    raw = RawIlan(
        title="Gelir İdaresi Başkanlığı 138 Sözleşmeli Personel Alacak",
        institution=clean_institution_name("Gelir İdaresi Başkanlığı 138 Sözleşmeli Personel Alacak"),
        source="memurlar_net",
        source_url="https://ilan.memurlar.net/ilan/87106.html",
        publish_date=date(2026, 11, 28),
        deadline=date(2026, 12, 9),
        raw_text=(
            "Tekniker (Bilgisayar) pozisyonu için Bilgisayar Programcılığı, Bilgisayar Teknolojisi, "
            "Bilgisayar Operatörlüğü ön lisans programlarından mezun olmak ve KPSS P93 puanına sahip olmak."
        ),
    )
    assert raw.institution == "Gelir İdaresi Başkanlığı"
    res = classify_ilan(raw)
    assert res.is_ce_eligible is False


def test_shared_pool_4001_included():
    raw = RawIlan(
        title="KPSS-2026/2 Merkezi Yerleştirme 4001 Kadroları",
        institution="ÖSYM",
        source="osym",
        source_url="https://www.osym.gov.tr/2026-2",
        publish_date=date(2026, 12, 1),
        deadline=date(2026, 12, 15),
        raw_text="Herhangi bir lisans programından mezun (4001) adaylar mülakat yapılmaksızın KPSS P3 puanı ile tercih yapabilir.",
    )
    res = classify_ilan(raw)
    assert res.is_ce_eligible is True
    assert res.is_shared_pool is True
    assert "4001" in res.tags


def test_dedup_and_date_parser():
    h1 = compute_content_hash("T.C. Sağlık Bakanlığı", "10 Sözleşmeli Bilişim Personeli", date(2026, 11, 30))
    h2 = compute_content_hash("t.c. saglik bakanligi", "10 sozlesmeli bilisim personeli", date(2026, 11, 30))
    assert h1 == h2
    assert parse_turkish_date("24.11.2026") == date(2026, 11, 24)
    assert parse_turkish_date("Son başvuru: 15 Aralık 2026") == date(2026, 12, 15)


@pytest.mark.parametrize(
    ("source", "title", "body"),
    [
        ("memurlar_net", "Belediye geçici 8 İŞÇİ alacak", ""),
        ("memurlar_net", "Kurum personel alımı (4 / D)", ""),
        ("resmigazete", "Personel alım ilanı", "İşçi statüsünde 10 personel alınacaktır."),
        ("memurlar_net", "Uzman personel alımı", "Belirsiz süreli (4857 sayılı İş Kanununa göre) iş sözleşmesi yapılır."),
        ("iskur_kurum_disi", "Büro personeli alımı", ""),
        ("memurlar_net", "Üniversite Öğretim Üyesi Alım İlanı", ""),
    ],
)
def test_excludes_non_civil_service_recruitment(source, title, body):
    assert is_non_civil_service_ilan(source, title, body)


def test_keeps_bilisim_role_with_worker_experience_requirement():
    assert not is_non_civil_service_ilan(
        "memurlar_net",
        "Üniversite sözleşmeli bilişim personeli alacak",
        "İşçi statüsünde bilişim personeli olarak geçtiği belgelenen hizmet süreleri dikkate alınır.",
    )


def test_shared_engineering_list_and_faculty_pool_included():
    raw_list = RawIlan(
        title="Rekabet Uzman Yardımcısı (Bilişim)",
        institution="Rekabet Kurumu",
        source="kariyer_kapisi",
        source_url="https://kariyerkapisi.gov.tr/IlanDetay?i=1",
        publish_date=date(2026, 11, 24),
        deadline=date(2026, 12, 21),
        raw_text="Bilgisayar, Adli Bilişim,\nYazılım ve Yapay Zekâ Mühendisliği lisans mezunları.",
    )
    res_list = classify_ilan(raw_list)
    assert res_list.is_ce_eligible is True

    raw_faculty = RawIlan(
        title="Zafer Kalkınma Ajansı Uzman Personel",
        institution="Zafer Kalkınma Ajansı",
        source="kamuilan_sbb",
        source_url="https://www.zafer.gov.tr/duyurular/227",
        publish_date=date(2026, 11, 4),
        deadline=date(2026, 12, 14),
        raw_text="Ortak havuz: Tüm mühendislik bölümleri ve Şehir ve Bölge Planlama mezunları.",
    )
    res_faculty = classify_ilan(raw_faculty)
    assert res_faculty.is_ce_eligible is True
    assert res_faculty.is_shared_pool is True


def test_akademik_and_non_ce_strictly_excluded():
    raw_akad = RawIlan(
        title="Araştırma Görevlisi / Bilgisayar Müh.",
        institution="Bursa Teknik Üniversitesi",
        source="resmigazete",
        source_url="https://www.resmigazete.gov.tr/ilanlar/20261208.pdf",
        publish_date=date(2026, 12, 8),
        deadline=date(2026, 12, 22),
        raw_text="Bilgisayar Mühendisliği lisans mezunu olmak, ALES 70, tezli yüksek lisans.",
    )
    assert classify_ilan(raw_akad).is_ce_eligible is False

    raw_non_ce = RawIlan(
        title="Siber Güvenlik Başkanlığı 255 Sözleşmeli Personel Alacak",
        institution="Siber Güvenlik Başkanlığı",
        source="memurlar_net",
        source_url="https://ilan.memurlar.net/ilan/87233.html",
        publish_date=date(2026, 12, 14),
        deadline=date(2026, 12, 25),
        raw_text=(
            "Ön lisans Bilgisayar Destekli Muhasebe, Ortaöğretim Bilişim Teknolojileri KPSS P94, "
            "Elektrik Mühendisliği ve Büro Personeli alınacaktır."
        ),
    )
    assert classify_ilan(raw_non_ce).is_ce_eligible is False


def test_cross_source_deduplication():
    sbb_row = {
        "source": "kamuilan_sbb",
        "source_url": "https://kamuilan.sbb.gov.tr/ilanDetay.aspx?kod=1",
        "content_hash": "h1",
        "institution": "GAZİ ÜNİVERSİTESİ",
        "title": "GAZİ ÜNİVERSİTESİ 20 SÖZLEŞMELİ PERSONEL ALACAK ( 14 Aralık - 29 Aralık)",
        "deadline": "2026-12-29",
        "publish_date": "2026-12-14",
        "quota": 20,
        "category_tag": "Açıktan",
    }
    memurlar_row = {
        "source": "memurlar_net",
        "source_url": "https://ilan.memurlar.net/ilan/87227.html",
        "content_hash": "h2",
        "institution": "Gazi Üniversitesi",
        "title": "Gazi Üniversitesi 20 sözleşmeli personel alacak",
        "deadline": "2026-12-29",
        "publish_date": "2026-12-14",
        "quota": 20,
        "category_tag": "Açıktan",
    }
    assert are_duplicate_ilanlar(sbb_row, memurlar_row) is True

    # Different deadlines (>4 days) & different roles (SBP vs 4/B) must NOT merge
    sbp_row = {
        "source": "resmigazete",
        "source_url": "https://resmigazete.gov.tr/1.pdf",
        "content_hash": "h3",
        "institution": "Selçuk Üniversitesi",
        "title": "İki bilişim pozisyonu",
        "deadline": "2026-12-14",
        "publish_date": "2026-11-27",
        "quota": 2,
        "category_tag": "SBP",
    }
    other_row = {
        "source": "kamuilan_sbb",
        "source_url": "https://kamuilan.sbb.gov.tr/2",
        "content_hash": "h4",
        "institution": "SELÇUK ÜNİVERSİTESİ",
        "title": "SELÇUK ÜNİVERSİTESİ - 18 SÖZLEŞMELİ PERSONEL ALACAK",
        "deadline": "2026-12-21",
        "publish_date": "2026-12-14",
        "quota": 18,
        "category_tag": "Açıktan",
    }
    assert are_duplicate_ilanlar(sbp_row, other_row) is False
