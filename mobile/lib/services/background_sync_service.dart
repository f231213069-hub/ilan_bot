import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:workmanager/workmanager.dart';

import '../core/constants.dart';
import 'notification_service.dart';

@pragma('vm:entry-point')
void backgroundCallbackDispatcher() {
  Workmanager().executeTask((taskName, inputData) async {
    WidgetsFlutterBinding.ensureInitialized();
    try {
      await BackgroundSyncService.checkNewCeIlanlarInBackground();
      return true;
    } catch (_) {
      return false;
    }
  });
}

class BackgroundSyncService {
  static Future<void> initialize() async {
    if (kIsWeb || !Platform.isAndroid) return;

    await Workmanager().initialize(backgroundCallbackDispatcher);
    await Workmanager().registerPeriodicTask(
      AppConstants.bgTaskUniqueName,
      AppConstants.bgTaskName,
      frequency: const Duration(minutes: 15),
      existingWorkPolicy: ExistingPeriodicWorkPolicy.keep,
      constraints: Constraints(
        networkType: NetworkType.connected,
      ),
    );
  }

  /// Queries Supabase REST API directly from the background worker for newly
  /// added `is_ce_eligible = true` announcements since `last_seen_ce_created_at`
  /// and fires a local Android notification.
  static Future<void> checkNewCeIlanlarInBackground() async {
    final prefs = await SharedPreferences.getInstance();
    final lastSeenRaw = prefs.getString(AppConstants.prefLastSeenCeCreatedAt);
    final notifiedIds =
        (prefs.getStringList(AppConstants.prefNotifiedCeIds) ?? const [])
            .toSet();

    final headers = {
      'apikey': AppConstants.supabaseAnonKey,
      'Authorization': 'Bearer ${AppConstants.supabaseAnonKey}',
      'Accept': 'application/json',
    };

    // First run before the app has ever fetched data: initialize watermark
    // without spamming historical announcements.
    if (lastSeenRaw == null || lastSeenRaw.isEmpty) {
      final initUri = Uri.parse(
        '${AppConstants.supabaseUrl}/rest/v1/ilanlar'
        '?select=id,created_at'
        '&is_ce_eligible=eq.true'
        '&order=created_at.desc'
        '&limit=1',
      );
      final resp = await http
          .get(initUri, headers: headers)
          .timeout(const Duration(seconds: 20));
      if (resp.statusCode == 200) {
        final rows = jsonDecode(resp.body) as List<dynamic>;
        if (rows.isNotEmpty) {
          final createdAt = rows.first['created_at']?.toString();
          if (createdAt != null && createdAt.isNotEmpty) {
            await prefs.setString(
              AppConstants.prefLastSeenCeCreatedAt,
              createdAt,
            );
          }
        }
      }
      return;
    }

    final queryUri = Uri.parse(
      '${AppConstants.supabaseUrl}/rest/v1/ilanlar',
    ).replace(
      queryParameters: {
        'select': 'id,title,institution,created_at',
        'is_ce_eligible': 'eq.true',
        'created_at': 'gt.$lastSeenRaw',
        'order': 'created_at.desc',
        'limit': '10',
      },
    );

    final resp = await http
        .get(queryUri, headers: headers)
        .timeout(const Duration(seconds: 20));
    if (resp.statusCode != 200) return;

    final rows = (jsonDecode(resp.body) as List<dynamic>)
        .map((e) => Map<String, dynamic>.from(e as Map))
        .where((row) {
      final id = row['id']?.toString() ?? '';
      final title = row['title']?.toString().trim() ?? '';
      return id.isNotEmpty && title != '404' && !notifiedIds.contains(id);
    }).toList();

    if (rows.isEmpty) return;

    await NotificationService.instance.init(requestPermission: false);

    if (rows.length == 1) {
      final row = rows.first;
      await NotificationService.instance.showNewCeIlanNotification(
        id: row['id'].toString(),
        title: row['title']?.toString() ?? 'Yeni ilan',
        institution: row['institution']?.toString() ?? '',
      );
    } else {
      final latest = rows.first;
      await NotificationService.instance.showMultipleNewCeIlanlarNotification(
        count: rows.length,
        latestTitle: latest['title']?.toString() ?? 'Yeni ilanlar',
        latestInstitution: latest['institution']?.toString() ?? '',
      );
    }

    // Advance watermark and remember notified IDs (cap at 100 entries).
    final newestCreatedAt = rows.first['created_at']?.toString();
    if (newestCreatedAt != null && newestCreatedAt.isNotEmpty) {
      await prefs.setString(
        AppConstants.prefLastSeenCeCreatedAt,
        newestCreatedAt,
      );
    }

    final updatedIds = <String>[
      ...rows.map((r) => r['id'].toString()),
      ...notifiedIds,
    ];
    await prefs.setStringList(
      AppConstants.prefNotifiedCeIds,
      updatedIds.take(100).toList(),
    );
  }
}
