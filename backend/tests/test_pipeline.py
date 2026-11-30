from datetime import date

from models import RawIlan
from processing.classifier import classify_ilan, clean_institution_name
from processing.dedup import compute_content_hash, parse_turkish_date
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
