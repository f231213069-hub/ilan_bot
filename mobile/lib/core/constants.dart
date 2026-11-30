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
  static const String cacheKeyStats = 'cached_stats';
}
