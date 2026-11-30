import 'dart:convert';
import 'package:hive_flutter/hive_flutter.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import '../../core/constants.dart';
import '../models/dashboard_stats.dart';
import '../models/ilan.dart';

class IlanRepository {
  final SupabaseClient _client;
  final Box _cacheBox;

  IlanRepository(this._client, this._cacheBox);

  /// 2026 KPSS Lisans (2026-09-01) sonrası tüm ilanları çeker; offline ise Hive cache'ten döner.
  Future<List<Ilan>> fetchIlanlar() async {
    try {
      final response = await _client
          .from('ilanlar')
          .select()
          .gte('publish_date', '2026-09-01')
          .order('is_active', ascending: false)
          .order('deadline', ascending: true, nullsFirst: false)
          .order('publish_date', ascending: false);

      final list = (response as List<dynamic>)
          .map((e) => Ilan.fromJson(Map<String, dynamic>.from(e)))
          .toList();

      await _cacheBox.put(
        AppConstants.cacheKeyIlanlar,
        jsonEncode(list.map((e) => e.toJson()).toList()),
      );
      return list;
    } catch (_) {
      final cached = _cacheBox.get(AppConstants.cacheKeyIlanlar) as String?;
      if (cached != null) {
        final decoded = jsonDecode(cached) as List<dynamic>;
        return decoded
            .map((e) => Ilan.fromJson(Map<String, dynamic>.from(e)))
            .toList();
      }
      rethrow;
    }
  }

  /// Dashboard istatistiklerini `dashboard_stats` view'ından çeker; offline ise cache'ten döner.
  Future<DashboardStats> fetchDashboardStats() async {
    try {
      final response =
          await _client.from('dashboard_stats').select().single();
      final stats =
          DashboardStats.fromJson(Map<String, dynamic>.from(response));
      await _cacheBox.put(
        AppConstants.cacheKeyStats,
        jsonEncode(stats.toJson()),
      );
      return stats;
    } catch (_) {
      final cached = _cacheBox.get(AppConstants.cacheKeyStats) as String?;
      if (cached != null) {
        return DashboardStats.fromJson(
          Map<String, dynamic>.from(jsonDecode(cached)),
        );
      }
      return const DashboardStats();
    }
  }
}
