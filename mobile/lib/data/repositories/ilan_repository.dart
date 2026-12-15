import 'dart:convert';
import 'package:hive_flutter/hive_flutter.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import '../../core/constants.dart';
import '../models/ilan.dart';

class IlanRepository {
  final SupabaseClient _client;
  final Box _cacheBox;

  IlanRepository(this._client, this._cacheBox);

  Future<List<Ilan>> fetchIlanlar() async {
    try {
      const pageSize = 500;
      final byId = <String, Ilan>{};
      for (var offset = 0;; offset += pageSize) {
        final page = await _client
            .from('ilanlar')
            .select()
            .gte('publish_date', '2026-09-01')
            .order('is_active', ascending: false)
            .order('deadline', ascending: true, nullsFirst: false)
            .order('publish_date', ascending: false)
            .order('id')
            .range(offset, offset + pageSize - 1);
        for (final ilan in _decodeIlanlar(page)) {
          byId.putIfAbsent(ilan.id, () => ilan);
        }
        if (page.length < pageSize) break;
      }

      final list = byId.values.toList(growable: false);
      await _cacheBox.put(
        AppConstants.cacheKeyIlanlar,
        jsonEncode(list.map((e) => e.toJson()).toList()),
      );
      await syncLastSeenCeTimestamp(list);
      return list;
    } catch (_) {
      final cached = _cacheBox.get(AppConstants.cacheKeyIlanlar) as String?;
      if (cached != null) {
        final byId = <String, Ilan>{};
        for (final ilan in _decodeIlanlar(jsonDecode(cached) as List<dynamic>)) {
          byId.putIfAbsent(ilan.id, () => ilan);
        }
        return byId.values.toList(growable: false);
      }
      rethrow;
    }
  }

  /// Subscribes to Supabase Realtime changes on `public.ilanlar`.
  RealtimeChannel subscribeToIlanlar({
    required void Function() onAnyChange,
    void Function(Ilan newIlan)? onInsert,
    void Function(bool isSubscribed)? onStatusChange,
  }) {
    final channel = _client.channel('public:ilanlar:live');
    channel
        .onPostgresChanges(
          event: PostgresChangeEvent.all,
          schema: 'public',
          table: 'ilanlar',
          callback: (payload) {
            if (payload.eventType == PostgresChangeEvent.insert &&
                payload.newRecord.isNotEmpty) {
              try {
                final inserted = Ilan.fromJson(
                  Map<String, dynamic>.from(payload.newRecord),
                );
                if (inserted.id.isNotEmpty && inserted.title.trim() != '404') {
                  onInsert?.call(inserted);
                }
              } catch (_) {
                // Ignore malformed realtime payloads and let full refresh handle it.
              }
            }
            onAnyChange();
          },
        )
        .subscribe((status, [error]) {
      onStatusChange?.call(status == RealtimeSubscribeStatus.subscribed);
    });
    return channel;
  }

  Future<void> unsubscribeChannel(RealtimeChannel channel) async {
    try {
      await _client.removeChannel(channel);
    } catch (_) {}
  }

  /// Advances the watermark used by background WorkManager notifications so
  /// already-viewed CE announcements are not notified again.
  Future<void> syncLastSeenCeTimestamp(List<Ilan> ilanlar) async {
    try {
      DateTime? newestCe;
      for (final ilan in ilanlar) {
        if (!ilan.isCeEligible || ilan.createdAt == null) continue;
        final created = ilan.createdAt!.toUtc();
        if (newestCe == null || created.isAfter(newestCe)) {
          newestCe = created;
        }
      }
      if (newestCe == null) return;

      final prefs = await SharedPreferences.getInstance();
      final existingRaw = prefs.getString(AppConstants.prefLastSeenCeCreatedAt);
      final existing =
          existingRaw != null ? DateTime.tryParse(existingRaw)?.toUtc() : null;
      if (existing == null || newestCe.isAfter(existing)) {
        await prefs.setString(
          AppConstants.prefLastSeenCeCreatedAt,
          newestCe.toIso8601String(),
        );
      }
    } catch (_) {
      // Non-critical watermark update.
    }
  }

  Iterable<Ilan> _decodeIlanlar(List<dynamic> rows) => rows
      .map((row) => Ilan.fromJson(Map<String, dynamic>.from(row)))
      .where(
        (ilan) =>
            ilan.id.isNotEmpty &&
            ilan.title.trim() != '404' &&
            (ilan.isCeEligible || ilan.isCivilServiceRecruitment),
      );
}
