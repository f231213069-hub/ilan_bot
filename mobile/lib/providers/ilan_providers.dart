import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:hive_flutter/hive_flutter.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import '../core/constants.dart';
import '../data/models/ilan.dart';
import '../data/repositories/ilan_repository.dart';
import '../services/notification_service.dart';

final themeModeProvider = StateProvider<ThemeMode>((ref) => ThemeMode.system);

final realtimeConnectedProvider = StateProvider<bool>((ref) => false);

final ilanRepositoryProvider = Provider<IlanRepository>((ref) {
  final client = Supabase.instance.client;
  final box = Hive.box(AppConstants.hiveBoxCache);
  return IlanRepository(client, box);
});

class IlanlarNotifier extends AsyncNotifier<List<Ilan>> {
  RealtimeChannel? _channel;
  Timer? _debounceTimer;
  bool _isRefreshingSilently = false;

  @override
  Future<List<Ilan>> build() async {
    final repo = ref.watch(ilanRepositoryProvider);
    _attachRealtime(repo);

    ref.onDispose(() {
      _debounceTimer?.cancel();
      final ch = _channel;
      _channel = null;
      if (ch != null) {
        unawaited(repo.unsubscribeChannel(ch));
      }
    });

    return repo.fetchIlanlar();
  }

  void _attachRealtime(IlanRepository repo) {
    final existing = _channel;
    if (existing != null) {
      unawaited(repo.unsubscribeChannel(existing));
    }

    _channel = repo.subscribeToIlanlar(
      onAnyChange: _scheduleSilentRefresh,
      onInsert: (newIlan) {
        final currentIds = state.valueOrNull?.map((e) => e.id).toSet() ?? {};
        if (newIlan.isCeEligible && !currentIds.contains(newIlan.id)) {
          unawaited(
            NotificationService.instance.showNewCeIlanNotification(
              id: newIlan.id,
              title: newIlan.title,
              institution: newIlan.institution,
            ),
          );
        }
      },
      onStatusChange: (connected) {
        ref.read(realtimeConnectedProvider.notifier).state = connected;
      },
    );
  }

  void _scheduleSilentRefresh() {
    _debounceTimer?.cancel();
    _debounceTimer = Timer(const Duration(milliseconds: 700), () {
      unawaited(_silentRefresh());
    });
  }

  Future<void> _silentRefresh() async {
    if (_isRefreshingSilently) return;
    _isRefreshingSilently = true;
    try {
      final repo = ref.read(ilanRepositoryProvider);
      final latest = await repo.fetchIlanlar();
      state = AsyncData(latest);
    } catch (_) {
      // Keep existing list on transient realtime refresh errors.
    } finally {
      _isRefreshingSilently = false;
    }
  }

  Future<void> refresh() async {
    final repo = ref.read(ilanRepositoryProvider);
    try {
      final latest = await repo.fetchIlanlar();
      state = AsyncData(latest);
    } catch (err, stack) {
      if (!state.hasValue) {
        state = AsyncError(err, stack);
      }
    }
  }
}

final allIlanlarProvider =
    AsyncNotifierProvider<IlanlarNotifier, List<Ilan>>(IlanlarNotifier.new);

/// Tab 1 (`PC Müh. İlanları`): Strictly `ilan.isCeEligible == true`
/// (4531 + Yazılım + SBP + Ortak Havuz).
final ceIlanlarProvider = Provider<AsyncValue<List<Ilan>>>((ref) {
  return ref.watch(allIlanlarProvider).whenData(
        (items) => items.where((ilan) => ilan.isCeEligible).toList(growable: false),
      );
});

/// Tab 2 (`Diğer Memur İlanları`): Strictly `ilan.isCeEligible == false`
/// (Genel memur, büro personeli, sağlık, zabıta vb.).
final otherIlanlarProvider = Provider<AsyncValue<List<Ilan>>>((ref) {
  return ref.watch(allIlanlarProvider).whenData(
        (items) => items.where((ilan) => !ilan.isCeEligible).toList(growable: false),
      );
});
