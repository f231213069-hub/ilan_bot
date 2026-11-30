import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../providers/ilan_providers.dart';
import '../widgets/dashboard_card.dart';
import '../widgets/ilan_card.dart';
import 'detail_screen.dart';

class HomeScreen extends ConsumerStatefulWidget {
  const HomeScreen({super.key});

  @override
  ConsumerState<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends ConsumerState<HomeScreen> {
  int _mainTabIndex = 0; // 0: PC Müh., 1: Diğer İlanlar
  int _ceSubTabIndex = 0; // 0: Deneyimsiz (0 yıl), 1: Deneyimli (SBP vb.)

  static const _filterTags = [
    'Uzman Yrd.',
    'SBP',
    'Merkezi',
    'Açıktan',
    'Mülakatlı',
    'Mülakatsız',
    'Akademik',
    'Banka/Savunma',
  ];

  Future<void> _refresh() async {
    ref.invalidate(allIlanlarProvider);
    ref.invalidate(dashboardStatsProvider);
  }

  @override
  Widget build(BuildContext context) {
    final statsAsync = ref.watch(dashboardStatsProvider);
    final onlyActive = ref.watch(onlyActiveProvider);
    final selectedTag = ref.watch(selectedTagProvider);
    final themeMode = ref.watch(themeModeProvider);

    final activeBucket = _mainTabIndex == 1
        ? IlanBucket.other
        : (_ceSubTabIndex == 0 ? IlanBucket.ceNoExp : IlanBucket.ceExp);

    final ilanlarAsync = ref.watch(filteredIlanlarProvider(activeBucket));

    return Scaffold(
      appBar: AppBar(
        title: const Text('KPSS İlan Takip (4531)'),
        actions: [
          IconButton(
            tooltip: 'Tema Değiştir',
            icon: Icon(
              themeMode == ThemeMode.dark ? Icons.light_mode : Icons.dark_mode,
            ),
            onPressed: () {
              ref.read(themeModeProvider.notifier).state =
                  themeMode == ThemeMode.dark
                      ? ThemeMode.light
                      : ThemeMode.dark;
            },
          ),
          IconButton(
            tooltip: 'Yenile',
            icon: const Icon(Icons.refresh),
            onPressed: _refresh,
          ),
        ],
      ),
      body: Column(
        children: [
          // 1. Dashboard İstatistik Kartı
          statsAsync.when(
            data: (stats) => DashboardCard(stats: stats),
            loading: () => const LinearProgressIndicator(minHeight: 2),
            error: (_, __) => const SizedBox.shrink(),
          ),

          // 2. Sekme 1 için Alt Sekme Seçici (Deneyimsiz vs Deneyimli)
          if (_mainTabIndex == 0)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
              child: SegmentedButton<int>(
                segments: const [
                  ButtonSegment(
                    value: 0,
                    label: Text('Deneyimsiz (0 Yıl)'),
                    icon: Icon(Icons.school_outlined, size: 16),
                  ),
                  ButtonSegment(
                    value: 1,
                    label: Text('Deneyimli (SBP)'),
                    icon: Icon(Icons.work_outline, size: 16),
                  ),
                ],
                selected: {_ceSubTabIndex},
                onSelectionChanged: (s) =>
                    setState(() => _ceSubTabIndex = s.first),
              ),
            ),

          // 3. Arama ve Sadece Aktifler
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 4, 12, 4),
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    decoration: InputDecoration(
                      hintText: 'Kurum, kadro veya etiket ara...',
                      prefixIcon: const Icon(Icons.search, size: 20),
                      isDense: true,
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                    onChanged: (v) =>
                        ref.read(searchQueryProvider.notifier).state = v,
                  ),
                ),
                const SizedBox(width: 8),
                FilterChip(
                  label: const Text('Aktif'),
                  selected: onlyActive,
                  onSelected: (v) =>
                      ref.read(onlyActiveProvider.notifier).state = v,
                ),
              ],
            ),
          ),

          // 4. Yatay Etiket Filtreleri
          SizedBox(
            height: 40,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 12),
              children: _filterTags.map((tag) {
                final isSelected = selectedTag == tag;
                return Padding(
                  padding: const EdgeInsets.only(right: 6),
                  child: ChoiceChip(
                    label: Text(tag),
                    selected: isSelected,
                    onSelected: (_) {
                      ref.read(selectedTagProvider.notifier).state =
                          isSelected ? null : tag;
                    },
                  ),
                );
              }).toList(),
            ),
          ),

          // 5. İlan Listesi
          Expanded(
            child: RefreshIndicator(
              onRefresh: _refresh,
              child: ilanlarAsync.when(
                data: (ilanlar) {
                  if (ilanlar.isEmpty) {
                    return const Center(
                      child: Text('Bu kriterlere uygun ilan bulunamadı.'),
                    );
                  }
                  return ListView.builder(
                    padding: const EdgeInsets.only(bottom: 16),
                    itemCount: ilanlar.length,
                    itemBuilder: (context, index) {
                      final ilan = ilanlar[index];
                      return IlanCard(
                        ilan: ilan,
                        onTap: () => Navigator.of(context).push(
                          MaterialPageRoute(
                            builder: (_) => DetailScreen(ilan: ilan),
                          ),
                        ),
                      );
                    },
                  );
                },
                loading: () =>
                    const Center(child: CircularProgressIndicator()),
                error: (err, _) => Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Text('Veriler yüklenemedi: $err'),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _mainTabIndex,
        onDestinationSelected: (idx) => setState(() => _mainTabIndex = idx),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.computer_outlined),
            selectedIcon: Icon(Icons.computer),
            label: 'PC Müh. (4531)',
          ),
          NavigationDestination(
            icon: Icon(Icons.account_balance_outlined),
            selectedIcon: Icon(Icons.account_balance),
            label: 'Diğer İlanlar',
          ),
        ],
      ),
    );
  }
}
