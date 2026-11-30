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
  int _tabIndex = 0; // 0: PC & Yazılım Müh. (+ SBP + 4001), 1: Diğer İlanlar

  static const _ceTags = [
    '4531 / Müh.',
    'SBP',
    '4001',
    'Uzman Yrd.',
    'Mülakatsız',
    'Mülakatlı',
    '4/B',
  ];

  static const _otherTags = [
    '4/B',
    'Uzman Yrd.',
    'Açıktan',
    'Akademik',
    'İşçi',
    'Mülakatsız',
  ];

  Future<void> _refresh() async {
    ref.invalidate(allIlanlarProvider);
    ref.invalidate(dashboardStatsProvider);
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final statsAsync = ref.watch(dashboardStatsProvider);
    final onlyActive = ref.watch(onlyActiveProvider);
    final selectedTag = ref.watch(selectedTagProvider);
    final themeMode = ref.watch(themeModeProvider);

    final activeBucket = _tabIndex == 0 ? IlanBucket.ce : IlanBucket.other;
    final ilanlarAsync = ref.watch(filteredIlanlarProvider(activeBucket));
    final tagOptions = _tabIndex == 0 ? _ceTags : _otherTags;

    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(7),
              decoration: BoxDecoration(
                color: cs.primary.withValues(alpha: 0.12),
                borderRadius: BorderRadius.circular(10),
              ),
              child: Icon(Icons.work_spaces_rounded,
                  size: 18, color: cs.primary),
            ),
            const SizedBox(width: 10),
            const Text('Kamu İlan Takip'),
          ],
        ),
        actions: [
          IconButton(
            tooltip: 'Tema Değiştir',
            icon: Icon(
              themeMode == ThemeMode.dark
                  ? Icons.light_mode_rounded
                  : Icons.dark_mode_rounded,
              size: 21,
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
            icon: const Icon(Icons.refresh_rounded, size: 22),
            onPressed: _refresh,
          ),
          const SizedBox(width: 4),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _refresh,
        child: CustomScrollView(
          slivers: [
            // 1. Üst Sayaç / Dashboard Kartı (Kaydırdıkça yukarı kayar, ekranı daraltmaz!)
            SliverToBoxAdapter(
              child: statsAsync.when(
                data: (stats) => DashboardCard(stats: stats),
                loading: () => const Padding(
                  padding: EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                  child: LinearProgressIndicator(minHeight: 3),
                ),
                error: (_, __) => const SizedBox.shrink(),
              ),
            ),

            // 2. Modern Arama Çubuğu
            SliverToBoxAdapter(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(14, 2, 14, 8),
                child: TextField(
                  decoration: InputDecoration(
                    hintText: _tabIndex == 0
                        ? 'Kurum, mühendis, SBP veya 4001 ara...'
                        : 'Büro personeli, kurum veya unvan ara...',
                    hintStyle: TextStyle(
                      fontSize: 13.5,
                      color: cs.onSurfaceVariant,
                    ),
                    prefixIcon: Icon(Icons.search_rounded,
                        size: 20, color: cs.onSurfaceVariant),
                    filled: true,
                    fillColor: cs.surface,
                    contentPadding: const EdgeInsets.symmetric(
                        horizontal: 14, vertical: 11),
                    enabledBorder: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(14),
                      borderSide: BorderSide(color: cs.outlineVariant),
                    ),
                    focusedBorder: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(14),
                      borderSide: BorderSide(color: cs.primary, width: 1.4),
                    ),
                  ),
                  onChanged: (v) =>
                      ref.read(searchQueryProvider.notifier).state = v,
                ),
              ),
            ),

            // 3. Yatay Filtre Çipleri
            SliverToBoxAdapter(
              child: SizedBox(
                height: 38,
                child: ListView(
                  scrollDirection: Axis.horizontal,
                  padding: const EdgeInsets.symmetric(horizontal: 14),
                  children: [
                    Padding(
                      padding: const EdgeInsets.only(right: 6),
                      child: FilterChip(
                        label: const Text('Sadece Aktif'),
                        selected: onlyActive,
                        visualDensity: VisualDensity.compact,
                        onSelected: (v) =>
                            ref.read(onlyActiveProvider.notifier).state = v,
                      ),
                    ),
                    for (final tag in tagOptions)
                      Padding(
                        padding: const EdgeInsets.only(right: 6),
                        child: ChoiceChip(
                          label: Text(tag),
                          selected: selectedTag == tag,
                          visualDensity: VisualDensity.compact,
                          onSelected: (_) {
                            ref.read(selectedTagProvider.notifier).state =
                                selectedTag == tag ? null : tag;
                          },
                        ),
                      ),
                  ],
                ),
              ),
            ),

            const SliverToBoxAdapter(child: SizedBox(height: 6)),

            // 4. İlan Kartları Listesi
            ilanlarAsync.when(
              data: (ilanlar) {
                if (ilanlar.isEmpty) {
                  return SliverFillRemaining(
                    hasScrollBody: false,
                    child: Center(
                      child: Padding(
                        padding: const EdgeInsets.all(32),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(Icons.inbox_outlined,
                                size: 44, color: cs.onSurfaceVariant),
                            const SizedBox(height: 10),
                            Text(
                              'Bu filtreye uygun ilan bulunamadı.',
                              style: TextStyle(
                                color: cs.onSurfaceVariant,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  );
                }
                return SliverPadding(
                  padding: const EdgeInsets.only(bottom: 20),
                  sliver: SliverList.builder(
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
                  ),
                );
              },
              loading: () => const SliverFillRemaining(
                hasScrollBody: false,
                child: Center(child: CircularProgressIndicator()),
              ),
              error: (err, _) => SliverFillRemaining(
                hasScrollBody: false,
                child: Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Text('Veriler yüklenemedi: $err'),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
      bottomNavigationBar: Container(
        decoration: BoxDecoration(
          border: Border(top: BorderSide(color: cs.outlineVariant, width: 1)),
        ),
        child: NavigationBar(
          selectedIndex: _tabIndex,
          onDestinationSelected: (idx) {
            setState(() => _tabIndex = idx);
            ref.read(selectedTagProvider.notifier).state = null;
          },
          destinations: const [
            NavigationDestination(
              icon: Icon(Icons.terminal_outlined),
              selectedIcon: Icon(Icons.terminal_rounded),
              label: 'PC & Yazılım / 4001',
            ),
            NavigationDestination(
              icon: Icon(Icons.account_balance_outlined),
              selectedIcon: Icon(Icons.account_balance_rounded),
              label: 'Diğer Kamu İlanları',
            ),
          ],
        ),
      ),
    );
  }
}
