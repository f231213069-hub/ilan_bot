import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:hive_flutter/hive_flutter.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import '../core/constants.dart';
import '../data/models/dashboard_stats.dart';
import '../data/models/ilan.dart';
import '../data/repositories/ilan_repository.dart';

final themeModeProvider = StateProvider<ThemeMode>((ref) => ThemeMode.system);

final ilanRepositoryProvider = Provider<IlanRepository>((ref) {
  final client = Supabase.instance.client;
  final box = Hive.box(AppConstants.hiveBoxCache);
  return IlanRepository(client, box);
});

final allIlanlarProvider = FutureProvider<List<Ilan>>((ref) async {
  return ref.watch(ilanRepositoryProvider).fetchIlanlar();
});

final dashboardStatsProvider = FutureProvider<DashboardStats>((ref) async {
  return ref.watch(ilanRepositoryProvider).fetchDashboardStats();
});

// Arama ve Filtre State'leri
final searchQueryProvider = StateProvider<String>((ref) => '');
final onlyActiveProvider = StateProvider<bool>((ref) => false);
final selectedTagProvider = StateProvider<String?>((ref) => null);

enum IlanBucket {
  ceNoExp, // Sekme 1 -> Alt Sekme 1: PC Müh. (Deneyim İstemeyenler)
  ceExp,   // Sekme 1 -> Alt Sekme 2: PC Müh. (Deneyim İsteyenler - SBP vb.)
  other,   // Sekme 2: PC Müh. Başvuramadığı Tüm İlanlar
}

final filteredIlanlarProvider =
    Provider.family<AsyncValue<List<Ilan>>, IlanBucket>((ref, bucket) {
  final ilanlarAsync = ref.watch(allIlanlarProvider);
  final query = ref.watch(searchQueryProvider).trim().toLowerCase();
  final onlyActive = ref.watch(onlyActiveProvider);
  final selectedTag = ref.watch(selectedTagProvider);

  return ilanlarAsync.whenData((list) {
    return list.where((ilan) {
      // 1. Sekme kırılımı
      switch (bucket) {
        case IlanBucket.ceNoExp:
          if (!ilan.isCeEligible || ilan.requiresExperience) return false;
          break;
        case IlanBucket.ceExp:
          if (!ilan.isCeEligible || !ilan.requiresExperience) return false;
          break;
        case IlanBucket.other:
          if (ilan.isCeEligible) return false;
          break;
      }

      // 2. Sadece aktifler filtresi
      if (onlyActive && !ilan.isActive) return false;

      // 3. Etiket filtresi
      if (selectedTag != null &&
          selectedTag.isNotEmpty &&
          ilan.categoryTag != selectedTag &&
          !ilan.tags.contains(selectedTag)) {
        return false;
      }

      // 4. Arama (Kurum, başlık, kategori)
      if (query.isNotEmpty) {
        final hay =
            '${ilan.institution} ${ilan.title} ${ilan.categoryTag} ${ilan.tags.join(" ")}'
                .toLowerCase();
        if (!hay.contains(query)) return false;
      }

      return true;
    }).toList();
  });
});
