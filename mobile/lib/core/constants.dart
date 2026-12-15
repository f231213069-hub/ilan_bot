class AppConstants {
  // flutter build apk --dart-define=SUPABASE_URL=... --dart-define=SUPABASE_ANON_KEY=...
  static const String supabaseUrl = String.fromEnvironment(
    'SUPABASE_URL',
    defaultValue: 'https://tpmghqmwdnmgdbdridsw.supabase.co',
  );

  static const String supabaseAnonKey = String.fromEnvironment(
    'SUPABASE_ANON_KEY',
    defaultValue: 'sb_publishable_UxVfjf6l4k7m1EW-DM4wig_vUJd4tzn',
  );

  static const String fcmTopicCeAlerts = 'ce_new_ilanlar';
  static const String hiveBoxCache = 'kpss_ilan_cache';
  static const String cacheKeyIlanlar = 'cached_ilanlar';

  // Local notification & background sync constants
  static const String notificationChannelId = 'ce_ilan_alerts';
  static const String notificationChannelName = 'PC Müh. İlan Bildirimleri';
  static const String notificationChannelDesc =
      'Yeni Bilgisayar Mühendisliği (4531), Yazılım, SBP ve Ortak Havuz ilanları';

  static const String prefLastSeenCeCreatedAt = 'last_seen_ce_created_at';
  static const String prefNotifiedCeIds = 'notified_ce_ids';

  static const String bgTaskUniqueName = 'kpss_ce_ilan_periodic_check';
  static const String bgTaskName = 'checkNewCeIlanlar';
}
