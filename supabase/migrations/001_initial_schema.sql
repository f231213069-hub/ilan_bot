-- ============================================================================
-- KPSS & Kamu İlan Takip Sistemi - İlk Veritabanı Şeması (Supabase / PostgreSQL)
-- Hedef Başlangıç Tarihi: 2026 KPSS Lisans (Eylül 2026 -> 2026-09-01)
-- ============================================================================

-- Gerekli eklentiler
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- 1. İLANLAR TABLOSU
CREATE TABLE IF NOT EXISTS public.ilanlar (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title               TEXT NOT NULL,                          -- İlan başlığı / Kadro-Ünvan
    institution         TEXT NOT NULL,                          -- Kurum adı
    source              TEXT NOT NULL,                          -- Kaynak kodu (kamuilan_sbb, resmigazete, memurlar_net, kariyer_kapisi, vb.)
    source_url          TEXT NOT NULL UNIQUE,                   -- Orijinal ilan URL'si (mükerrer kontrolü 1)
    pdf_url             TEXT,                                   -- Varsa doğrudan PDF linki
    content_hash        TEXT UNIQUE,                            -- Normalize(kurum + başlık + son_tarih) SHA-256 (çapraz kaynak mükerrer kontrolü 2)

    -- Tarih ve Durum Bilgileri
    publish_date        DATE NOT NULL,                          -- İlan yayın tarihi
    deadline            DATE,                                   -- Son başvuru tarihi (NULL ise belirsiz/sürekli)
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,          -- Başvuru devam ediyor mu?

    -- Sınıflandırma (Bilgisayar Mühendisliği - Nitelik Kodu 4531)
    is_ce_eligible      BOOLEAN NOT NULL DEFAULT FALSE,         -- Sekme 1: PC Müh. başvurabilir mi? (4531 + ortak havuz)
    is_shared_pool      BOOLEAN NOT NULL DEFAULT FALSE,         -- Ortak havuz mu? (4001, Mühendislik Fak., Uzman Yrd. vb.)
    requires_experience BOOLEAN NOT NULL DEFAULT FALSE,         -- Alt Sekme: Deneyim istiyor mu? (SBP, 3-5 yıl tecrübe vb.)
    category_tag        TEXT NOT NULL DEFAULT 'Diger',          -- Ana kategori etiketi (Uzman Yrd., SBP, Merkezi, Aciktan, Akademik, Banka/Savunma, Diger)
    tags                TEXT[] NOT NULL DEFAULT '{}',           -- Ek etiketler (ör. {'Mülakatlı', '4/B', 'KPSS P3'})

    -- Şartlar ve Kontenjan
    kpss_type           TEXT,                                   -- Ör: 'P3', 'P1', 'P48', 'KPSS Şartsız'
    min_kpss_score      NUMERIC(5,2),                           -- Ör: 70.00, 80.00
    yds_requirement     TEXT,                                   -- Ör: 'YDS 70 (C)', 'YDS Yok', 'YDS 50'
    quota               INTEGER,                                -- Kontenjan sayısı

    -- Özet ve Ham Veri
    summary_json        JSONB NOT NULL DEFAULT '{}'::jsonb,     -- Detay ekranı için yapılandırılmış madde madde özet
    raw_text            TEXT,                                   -- İlanın tam metni veya PDF'ten çıkarılan ham metin

    -- Bildirim ve Zaman Damgaları
    is_notified         BOOLEAN NOT NULL DEFAULT FALSE,         -- FCM Push Notification gönderildi mi?
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- İndeksler (Mobil uygulama filtreleri ve hızlı arama için)
CREATE INDEX IF NOT EXISTS idx_ilanlar_ce_exp_active
    ON public.ilanlar (is_ce_eligible, requires_experience, is_active, deadline ASC);

CREATE INDEX IF NOT EXISTS idx_ilanlar_publish_date
    ON public.ilanlar (publish_date DESC);

CREATE INDEX IF NOT EXISTS idx_ilanlar_source
    ON public.ilanlar (source);

CREATE INDEX IF NOT EXISTS idx_ilanlar_tags_gin
    ON public.ilanlar USING GIN (tags);

CREATE INDEX IF NOT EXISTS idx_ilanlar_title_trgm
    ON public.ilanlar USING GIN (title gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_ilanlar_institution_trgm
    ON public.ilanlar USING GIN (institution gin_trgm_ops);

-- updated_at otomatik güncelleme tetikleyicisi
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_ilanlar_updated_at ON public.ilanlar;
CREATE TRIGGER trg_ilanlar_updated_at
    BEFORE UPDATE ON public.ilanlar
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

-- 2. TARAMA LOGLARI TABLOSU (Dashboard "Son tarama" ve bot izleme için)
CREATE TABLE IF NOT EXISTS public.scrape_runs (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    started_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at         TIMESTAMPTZ,
    status              TEXT NOT NULL DEFAULT 'running',        -- running, success, partial, failed
    sources_checked     TEXT[] NOT NULL DEFAULT '{}',
    new_count           INTEGER NOT NULL DEFAULT 0,
    updated_count       INTEGER NOT NULL DEFAULT 0,
    error_summary       JSONB DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_scrape_runs_finished_at
    ON public.scrape_runs (finished_at DESC);

-- 3. SÜRESİ DOLAN İLANLARI GÜNCELLEME FONKSİYONU (Cron/Bot sonunda çağrılır)
CREATE OR REPLACE FUNCTION public.refresh_active_statuses()
RETURNS INTEGER AS $$
DECLARE
    affected_rows INTEGER;
BEGIN
    UPDATE public.ilanlar
    SET is_active = FALSE
    WHERE is_active = TRUE
      AND deadline IS NOT NULL
      AND deadline < CURRENT_DATE;

    GET DIAGNOSTICS affected_rows = ROW_COUNT;
    RETURN affected_rows;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- 4. DASHBOARD İSTATİSTİK VIEW'I (2026 KPSS Lisans - Eylül 2026 sonrası)
CREATE OR REPLACE VIEW public.dashboard_stats AS
WITH base AS (
    SELECT *
    FROM public.ilanlar
    WHERE publish_date >= DATE '2026-09-01'
),
last_run AS (
    SELECT finished_at
    FROM public.scrape_runs
    WHERE status IN ('success', 'partial')
    ORDER BY finished_at DESC
    LIMIT 1
)
SELECT
    COUNT(*)                                                                            AS total_count,
    COUNT(*) FILTER (WHERE is_active)                                                   AS active_count,
    COUNT(*) FILTER (WHERE NOT is_active)                                               AS expired_count,

    -- PC Müh. (Deneyim İstemeyen)
    COUNT(*) FILTER (WHERE is_ce_eligible AND NOT requires_experience)                  AS ce_no_exp_total,
    COUNT(*) FILTER (WHERE is_ce_eligible AND NOT requires_experience AND is_active)    AS ce_no_exp_active,

    -- PC Müh. (Deneyim İsteyen - SBP vb.)
    COUNT(*) FILTER (WHERE is_ce_eligible AND requires_experience)                      AS ce_exp_total,
    COUNT(*) FILTER (WHERE is_ce_eligible AND requires_experience AND is_active)        AS ce_exp_active,

    -- Diğer İlanlar (PC Müh. Başvuramadıkları)
    COUNT(*) FILTER (WHERE NOT is_ce_eligible)                                          AS other_total,
    COUNT(*) FILTER (WHERE NOT is_ce_eligible AND is_active)                            AS other_active,

    -- Son tarama zamanı
    (SELECT finished_at FROM last_run)                                                  AS last_scraped_at
FROM base;

-- 5. ROW LEVEL SECURITY (RLS) POLİTİKALARI
ALTER TABLE public.ilanlar ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scrape_runs ENABLE ROW LEVEL SECURITY;

-- Mobil uygulama (anon key) sadece okuyabilir
CREATE POLICY "Public read ilanlar"
    ON public.ilanlar FOR SELECT
    USING (true);

CREATE POLICY "Public read scrape_runs"
    ON public.scrape_runs FOR SELECT
    USING (true);

-- Yazma/Güncelleme işlemleri yalnızca service_role (Python bot) tarafından yapılır.
