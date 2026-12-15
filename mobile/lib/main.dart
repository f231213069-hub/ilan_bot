import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:hive_flutter/hive_flutter.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import 'core/constants.dart';
import 'core/theme.dart';
import 'presentation/screens/home_screen.dart';
import 'providers/ilan_providers.dart';
import 'services/background_sync_service.dart';
import 'services/notification_service.dart';

Future<void> _initOptionalFirebasePush() async {
  try {
    await Firebase.initializeApp();
    final messaging = FirebaseMessaging.instance;
    await messaging.requestPermission();
    await messaging.subscribeToTopic(AppConstants.fcmTopicCeAlerts);
  } catch (_) {
    // google-services.json eklenmemişse uygulama çökmeden devam eder.
    // Birincil bildirim motoru WorkManager + Local Notifications'dır.
  }
}

Future<void> _initLocalNotificationsAndBackgroundSync() async {
  try {
    await NotificationService.instance.init(requestPermission: true);
  } catch (_) {
    // Bildirim izni/kurulumu hata verirse uygulama açılışını engelleme.
  }
  try {
    await BackgroundSyncService.initialize();
  } catch (_) {
    // WorkManager kurulumu desteklenmeyen platformlarda sessizce atlanır.
  }
}

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  await Hive.initFlutter();
  await Hive.openBox(AppConstants.hiveBoxCache);

  await Supabase.initialize(
    url: AppConstants.supabaseUrl,
    publishableKey: AppConstants.supabaseAnonKey,
  );

  await _initLocalNotificationsAndBackgroundSync();
  await _initOptionalFirebasePush();

  runApp(const ProviderScope(child: KpssIlanApp()));
}

class KpssIlanApp extends ConsumerWidget {
  const KpssIlanApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final themeMode = ref.watch(themeModeProvider);
    return MaterialApp(
      title: 'KPSS İlan Takip',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      darkTheme: AppTheme.dark,
      themeMode: themeMode,
      home: const HomeScreen(),
    );
  }
}
