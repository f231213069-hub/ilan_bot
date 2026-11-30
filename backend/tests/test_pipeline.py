from datetime import date

from models import RawIlan
from processing.classifier import classify_ilan
from processing.dedup import compute_content_hash, parse_turkish_date
from processing.summarizer import build_rule_based_summary


def test_direct_ce_no_experience_uzman_yrd():
    raw = RawIlan(
        title="25 Hazine ve Maliye Uzman Yardımcısı Alım İlanı",
        institution="T.C. Hazine ve Maliye Bakanlığı",
        source="kamuilan_sbb",
        source_url="https://kamuilan.sbb.gov.tr/ilan/1",
        publish_date=date(2026, 11, 10),
        deadline=date(2026, 12, 10),
        raw_text=(
            "Bilgisayar Mühendisliği (4531) bölümü mezunları başvurabilir. "
            "KPSS P3 puan türünden en az 75 puan almış olmak. "
            "YDS en az C düzeyi (70) puan şartı vardır. "
            "Başvurular Kariyer Kapısı üzerinden yapılacaktır. Yazılı sınav ve sözlü mülakat yapılacaktır."
        ),
    )
    res = classify_ilan(raw)
    assert res.is_ce_eligible is True
    assert res.is_shared_pool is False
    assert res.requires_experience is False
    assert res.category_tag == "Uzman Yrd."
    assert "Mülakatlı" in res.tags
    assert res.kpss_type == "P3"
    assert res.min_kpss_score == 75.0
    assert res.yds_requirement == "YDS 70 (C)"
    assert res.quota == 25

    summary = build_rule_based_summary(raw, res)
    assert summary["kontenjan"] == 25
    assert "Kariyer Kapısı" in summary["basvuru_sekli"]


def test_sbp_requires_experience():
    raw = RawIlan(
        title="10 Sözleşmeli Bilişim Personeli Alımı",
        institution="Sağlık Bakanlığı",
        source="resmigazete",
        source_url="https://resmigazete.gov.tr/ilan/2",
        publish_date=date(2026, 10, 5),
        deadline=date(2026, 10, 25),
        raw_text=(
            "375 sayılı Kanun Hükmünde Kararnamenin Ek 6 ncı maddesi uyarınca "
            "Sözleşmeli Bilişim Personeli alınacaktır. Bilgisayar Mühendisliği mezunları "
            "en az 3 yıl mesleki tecrübe ve KPSS P3 70 puan şartı ile başvurabilir."
        ),
    )
    res = classify_ilan(raw)
    assert res.is_ce_eligible is True
    assert res.requires_experience is True
    assert res.category_tag == "SBP"
    assert "SBP" in res.tags


def test_shared_pool_4001():
    raw = RawIlan(
        title="KPSS-2026/2 Merkezi Yerleştirme 4001 Kadroları",
        institution="ÖSYM",
        source="osym",
        source_url="https://osym.gov.tr/2026-2",
        publish_date=date(2026, 12, 1),
        deadline=date(2026, 12, 15),
        raw_text="Herhangi bir lisans programından mezun (4001) adaylar mülakat yapılmaksızın KPSS P3 puanı ile tercih yapabilir.",
    )
    res = classify_ilan(raw)
    assert res.is_ce_eligible is True
    assert res.is_shared_pool is True
    assert res.requires_experience is False
    assert "Merkezi" in res.tags
    assert "Mülakatsız" in res.tags


def test_non_ce_ilan():
    raw = RawIlan(
        title="50 Hemşire Alım İlanı",
        institution="Ankara Üniversitesi",
        source="memurlar_net",
        source_url="https://ilan.memurlar.net/ilan/999",
        publish_date=date(2026, 11, 1),
        deadline=date(2026, 11, 20),
        raw_text="Hemşirelik bölümü lisans mezunları KPSS P3 puanı ile başvurabilir.",
    )
    res = classify_ilan(raw)
    assert res.is_ce_eligible is False
    assert res.is_shared_pool is False


def test_dedup_and_date_parser():
    h1 = compute_content_hash("T.C. Sağlık Bakanlığı", "10 Sözleşmeli Bilişim Personeli", date(2026, 11, 30))
    h2 = compute_content_hash("t.c. saglik bakanligi", "10 sozlesmeli bilisim personeli", date(2026, 11, 30))
    assert h1 == h2

    assert parse_turkish_date("24.11.2026") == date(2026, 11, 24)
    assert parse_turkish_date("Son başvuru: 15 Aralık 2026") == date(2026, 12, 15)
