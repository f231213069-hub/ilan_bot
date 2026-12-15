import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/theme.dart';
import '../../data/models/ilan.dart';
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
  int _tabIndex = 0;
  final ScrollController _ceScrollController = ScrollController();
  final ScrollController _otherScrollController = ScrollController();

  @override
  void dispose() {
    _ceScrollController.dispose();
    _otherScrollController.dispose();
    super.dispose();
  }

  Future<void> _refresh() async {
    await ref.read(allIlanlarProvider.notifier).refresh();
  }

  void _selectTab(int index) {
    if (_tabIndex == index) {
      final controller =
          index == 0 ? _ceScrollController : _otherScrollController;
      if (controller.hasClients) {
        controller.animateTo(
          0,
          duration: const Duration(milliseconds: 250),
          curve: Curves.easeOut,
        );
      }
      return;
    }
    setState(() => _tabIndex = index);
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = theme.colorScheme;
    final isDark = theme.brightness == Brightness.dark;
    final allAsync = ref.watch(allIlanlarProvider);
    final ceAsync = ref.watch(ceIlanlarProvider);
    final otherAsync = ref.watch(otherIlanlarProvider);
    final isLive = ref.watch(realtimeConnectedProvider);

    final ceCount = ceAsync.valueOrNull?.length;
    final otherCount = otherAsync.valueOrNull?.length;

    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            DecoratedBox(
              decoration: BoxDecoration(
                color: colors.primaryContainer,
                borderRadius: BorderRadius.circular(11),
              ),
              child: Padding(
                padding: const EdgeInsets.all(8),
                child: Icon(
                  Icons.account_balance_rounded,
                  size: 19,
                  color: colors.onPrimaryContainer,
                ),
              ),
            ),
            const SizedBox(width: 10),
            const Flexible(child: Text('Kamu İlan Takip')),
          ],
        ),
        actions: [
          IconButton(
            tooltip: isDark ? 'Açık temaya geç' : 'Koyu temaya geç',
            icon: Icon(
              isDark ? Icons.light_mode_outlined : Icons.dark_mode_outlined,
            ),
            onPressed: () => ref.read(themeModeProvider.notifier).state =
                isDark ? ThemeMode.light : ThemeMode.dark,
          ),
          IconButton(
            tooltip: 'İlanları yenile',
            icon: const Icon(Icons.refresh_rounded),
            onPressed: allAsync.isLoading ? null : _refresh,
          ),
          const SizedBox(width: 4),
        ],
      ),
      body: SafeArea(
        bottom: false,
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 680),
            child: IndexedStack(
              index: _tabIndex,
              children: [
                _IlanTabView(
                  key: const ValueKey('tab_ce_ilanlar'),
                  controller: _ceScrollController,
                  ilanlarAsync: ceAsync,
                  onRefresh: _refresh,
                  headerTitle: 'PC Müh. İlanları',
                  headerSubtitle: '4531 • Yazılım • SBP • Ortak Havuz',
                  sectionLabel: 'Bilgisayar Mühendisliğine Uygun İlanlar',
                  emptyMessage:
                      'Şu an kriterlere uygun PC Mühendisliği ilanı bulunmuyor.',
                  accentColor: AppTheme.brandIndigo,
                  headerIcon: Icons.computer_rounded,
                  isLive: isLive,
                ),
                _IlanTabView(
                  key: const ValueKey('tab_other_ilanlar'),
                  controller: _otherScrollController,
                  ilanlarAsync: otherAsync,
                  onRefresh: _refresh,
                  headerTitle: 'Diğer Memur İlanları',
                  headerSubtitle: 'Genel Memur • Büro • Sağlık • Zabıta vb.',
                  sectionLabel: 'Diğer Kamu & Memur İlanları',
                  emptyMessage: 'Şu an diğer memur ilanı bulunmuyor.',
                  accentColor: const Color(0xFF0F766E),
                  headerIcon: Icons.account_balance_rounded,
                  isLive: isLive,
                ),
              ],
            ),
          ),
        ),
      ),
      bottomNavigationBar: DecoratedBox(
        decoration: BoxDecoration(
          border: Border(top: BorderSide(color: colors.outlineVariant)),
        ),
        child: NavigationBar(
          selectedIndex: _tabIndex,
          onDestinationSelected: _selectTab,
          destinations: [
            NavigationDestination(
              icon: _TabBadgeIcon(
                icon: Icons.computer_outlined,
                count: ceCount,
              ),
              selectedIcon: _TabBadgeIcon(
                icon: Icons.computer_rounded,
                count: ceCount,
              ),
              label: 'PC Müh. İlanları',
            ),
            NavigationDestination(
              icon: _TabBadgeIcon(
                icon: Icons.account_balance_outlined,
                count: otherCount,
              ),
              selectedIcon: _TabBadgeIcon(
                icon: Icons.account_balance_rounded,
                count: otherCount,
              ),
              label: 'Diğer Memur İlanları',
            ),
          ],
        ),
      ),
    );
  }
}

class _TabBadgeIcon extends StatelessWidget {
  const _TabBadgeIcon({required this.icon, required this.count});

  final IconData icon;
  final int? count;

  @override
  Widget build(BuildContext context) {
    if (count == null) {
      return Icon(icon);
    }
    return Badge(
      label: Text(count! > 999 ? '999+' : '$count'),
      child: Icon(icon),
    );
  }
}

class _IlanTabView extends StatelessWidget {
  const _IlanTabView({
    super.key,
    required this.controller,
    required this.ilanlarAsync,
    required this.onRefresh,
    required this.headerTitle,
    required this.headerSubtitle,
    required this.sectionLabel,
    required this.emptyMessage,
    required this.accentColor,
    required this.headerIcon,
    required this.isLive,
  });

  final ScrollController controller;
  final AsyncValue<List<Ilan>> ilanlarAsync;
  final Future<void> Function() onRefresh;
  final String headerTitle;
  final String headerSubtitle;
  final String sectionLabel;
  final String emptyMessage;
  final Color accentColor;
  final IconData headerIcon;
  final bool isLive;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return RefreshIndicator(
      onRefresh: onRefresh,
      child: CustomScrollView(
        controller: controller,
        physics: const AlwaysScrollableScrollPhysics(),
        slivers: ilanlarAsync.when(
          data: (ilanlar) {
            final activeCount = ilanlar.where((ilan) => ilan.isActive).length;
            return [
              SliverToBoxAdapter(
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(16, 10, 16, 10),
                  child: DashboardCard(
                    title: headerTitle,
                    subtitle: headerSubtitle,
                    total: ilanlar.length,
                    active: activeCount,
                    accentColor: accentColor,
                    icon: headerIcon,
                    isLive: isLive,
                  ),
                ),
              ),
              SliverToBoxAdapter(
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(18, 4, 18, 6),
                  child: Row(
                    children: [
                      Expanded(
                        child: Text(
                          sectionLabel,
                          style: theme.textTheme.labelLarge?.copyWith(
                            color: theme.colorScheme.onSurfaceVariant,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                      Text(
                        '${ilanlar.length} kayıt',
                        style: theme.textTheme.labelMedium?.copyWith(
                          color: theme.colorScheme.onSurfaceVariant,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              if (ilanlar.isEmpty)
                _ListMessage(
                  icon: Icons.inbox_outlined,
                  title: emptyMessage,
                )
              else
                SliverPadding(
                  padding: const EdgeInsets.only(bottom: 16),
                  sliver: SliverList.builder(
                    itemCount: ilanlar.length,
                    itemBuilder: (context, index) {
                      final ilan = ilanlar[index];
                      return IlanCard(
                        key: ValueKey(ilan.id),
                        ilan: ilan,
                        onTap: () => Navigator.of(context).push(
                          MaterialPageRoute<void>(
                            builder: (_) => DetailScreen(ilan: ilan),
                          ),
                        ),
                      );
                    },
                  ),
                ),
            ];
          },
          loading: () => const [
            SliverFillRemaining(
              hasScrollBody: false,
              child: Center(child: CircularProgressIndicator()),
            ),
          ],
          error: (_, __) => [
            _ListMessage(
              icon: Icons.cloud_off_outlined,
              title: 'İlanlar yüklenemedi.',
              action: OutlinedButton.icon(
                onPressed: onRefresh,
                icon: const Icon(Icons.refresh_rounded),
                label: const Text('Tekrar dene'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _ListMessage extends StatelessWidget {
  const _ListMessage({required this.icon, required this.title, this.action});

  final IconData icon;
  final String title;
  final Widget? action;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return SliverFillRemaining(
      hasScrollBody: false,
      child: Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(icon, size: 38, color: theme.colorScheme.onSurfaceVariant),
              const SizedBox(height: 12),
              Text(
                title,
                style: theme.textTheme.titleMedium,
                textAlign: TextAlign.center,
              ),
              if (action != null) ...[const SizedBox(height: 12), action!],
            ],
          ),
        ),
      ),
    );
  }
}
