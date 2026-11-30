import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../../data/models/dashboard_stats.dart';

class DashboardCard extends StatelessWidget {
  final DashboardStats stats;

  const DashboardCard({super.key, required this.stats});

  String _formatLastScraped(DateTime? dt) {
    if (dt == null) return 'Son tarama: Henüz yapılmadı';
    final now = DateTime.now();
    final isToday =
        dt.year == now.year && dt.month == now.month && dt.day == now.day;
    final timeStr = DateFormat('HH:mm').format(dt);
    if (isToday) return 'Son tarama: Bugün $timeStr';
    return 'Son tarama: ${DateFormat('dd.MM.yyyy HH:mm').format(dt)}';
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;

    return Card(
      margin: const EdgeInsets.fromLTRB(12, 8, 12, 6),
      color: cs.surfaceContainerHighest.withOpacity(0.55),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(Icons.analytics_outlined, size: 18, color: cs.primary),
                const SizedBox(width: 6),
                Text(
                  '2026 KPSS Sonrası Özet',
                  style: Theme.of(context)
                      .textTheme
                      .titleSmall
                      ?.copyWith(fontWeight: FontWeight.bold),
                ),
                const Spacer(),
                Text(
                  _formatLastScraped(stats.lastScrapedAt),
                  style: Theme.of(context)
                      .textTheme
                      .labelSmall
                      ?.copyWith(color: cs.onSurfaceVariant),
                ),
              ],
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                _StatPill(
                  label: 'Toplam',
                  value: '${stats.totalCount}',
                  color: cs.primary,
                ),
                const SizedBox(width: 8),
                _StatPill(
                  label: 'Aktif',
                  value: '${stats.activeCount}',
                  color: Colors.green.shade700,
                ),
                const SizedBox(width: 8),
                _StatPill(
                  label: 'Süresi Dolan',
                  value: '${stats.expiredCount}',
                  color: Colors.grey.shade600,
                ),
              ],
            ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 4,
              children: [
                _MiniBreakdown(
                  label: 'PC Müh. (Deneyimsiz)',
                  active: stats.ceNoExpActive,
                  total: stats.ceNoExpTotal,
                ),
                _MiniBreakdown(
                  label: 'PC Müh. (SBP/Deneyimli)',
                  active: stats.ceExpActive,
                  total: stats.ceExpTotal,
                ),
                _MiniBreakdown(
                  label: 'Diğer',
                  active: stats.otherActive,
                  total: stats.otherTotal,
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _StatPill extends StatelessWidget {
  final String label;
  final String value;
  final Color color;

  const _StatPill({
    required this.label,
    required this.value,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 8, horizontal: 10),
        decoration: BoxDecoration(
          color: color.withOpacity(0.12),
          borderRadius: BorderRadius.circular(10),
          border: Border.all(color: color.withOpacity(0.3)),
        ),
        child: Column(
          children: [
            Text(
              value,
              style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.bold,
                    color: color,
                  ),
            ),
            Text(
              label,
              style: Theme.of(context).textTheme.labelSmall,
              overflow: TextOverflow.ellipsis,
            ),
          ],
        ),
      ),
    );
  }
}

class _MiniBreakdown extends StatelessWidget {
  final String label;
  final int active;
  final int total;

  const _MiniBreakdown({
    required this.label,
    required this.active,
    required this.total,
  });

  @override
  Widget build(BuildContext context) {
    return Text(
      '$label: $active/$total',
      style: Theme.of(context).textTheme.labelSmall?.copyWith(
            color: Theme.of(context).colorScheme.onSurfaceVariant,
          ),
    );
  }
}
