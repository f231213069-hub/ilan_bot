import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../../data/models/ilan.dart';

class IlanCard extends StatelessWidget {
  final Ilan ilan;
  final VoidCallback onTap;

  const IlanCard({
    super.key,
    required this.ilan,
    required this.onTap,
  });

  Widget _buildStatusBadge() {
    if (!ilan.isActive) {
      return _Badge(text: 'SÜRESİ DOLDU', color: Colors.grey.shade600);
    }
    if (ilan.isUrgent) {
      final days = ilan.remainingDays ?? 0;
      final label = days == 0 ? 'SON GÜN' : 'SON $days GÜN';
      return _Badge(text: label, color: Colors.deepOrange.shade700);
    }
    return _Badge(text: 'AKTİF', color: Colors.green.shade700);
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final dateFmt = DateFormat('dd.MM.yyyy');
    final deadlineStr =
        ilan.deadline != null ? dateFmt.format(ilan.deadline!) : 'Belirsiz';

    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(14),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Üst satır: Kurum + Durum Rozeti
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: Text(
                      ilan.institution,
                      style: Theme.of(context).textTheme.labelMedium?.copyWith(
                            color: cs.primary,
                            fontWeight: FontWeight.w600,
                          ),
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                  const SizedBox(width: 8),
                  _buildStatusBadge(),
                ],
              ),
              const SizedBox(height: 6),

              // Başlık / Kadro
              Text(
                ilan.title,
                style: Theme.of(context)
                    .textTheme
                    .titleSmall
                    ?.copyWith(fontWeight: FontWeight.bold),
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
              ),
              const SizedBox(height: 8),

              // Etiketler: Kategori, KPSS, YDS, Kontenjan
              Wrap(
                spacing: 6,
                runSpacing: 6,
                children: [
                  _InfoChip(
                    label: ilan.categoryTag,
                    icon: Icons.label_outline,
                  ),
                  if (ilan.kpssBadgeText != null)
                    _InfoChip(
                      label: ilan.kpssBadgeText!,
                      icon: Icons.school_outlined,
                    ),
                  if (ilan.ydsRequirement != null &&
                      ilan.ydsRequirement != 'YDS Yok')
                    _InfoChip(
                      label: ilan.ydsRequirement!,
                      icon: Icons.translate,
                    ),
                  if (ilan.quota != null)
                    _InfoChip(
                      label: '${ilan.quota} Kişi',
                      icon: Icons.people_outline,
                    ),
                  for (final tag in ilan.tags.take(2))
                    if (tag != ilan.categoryTag)
                      _InfoChip(label: tag),
                ],
              ),
              const SizedBox(height: 10),

              // Alt satır: Son Başvuru Tarihi + Kaynak
              Row(
                children: [
                  Icon(Icons.event_outlined,
                      size: 15, color: cs.onSurfaceVariant),
                  const SizedBox(width: 4),
                  Text(
                    'Son Başvuru: $deadlineStr',
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(
                          color: ilan.isUrgent
                              ? Colors.deepOrange.shade700
                              : cs.onSurfaceVariant,
                          fontWeight: ilan.isUrgent
                              ? FontWeight.bold
                              : FontWeight.normal,
                        ),
                  ),
                  const Spacer(),
                  Text(
                    ilan.source,
                    style: Theme.of(context)
                        .textTheme
                        .labelSmall
                        ?.copyWith(color: cs.onSurfaceVariant),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _Badge extends StatelessWidget {
  final String text;
  final Color color;

  const _Badge({required this.text, required this.color});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: color,
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(
        text,
        style: const TextStyle(
          color: Colors.white,
          fontSize: 10,
          fontWeight: FontWeight.bold,
        ),
      ),
    );
  }
}

class _InfoChip extends StatelessWidget {
  final String label;
  final IconData? icon;

  const _InfoChip({required this.label, this.icon});

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: cs.secondaryContainer.withOpacity(0.6),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (icon != null) ...[
            Icon(icon, size: 13, color: cs.onSecondaryContainer),
            const SizedBox(width: 4),
          ],
          Text(
            label,
            style: TextStyle(
              fontSize: 11,
              color: cs.onSecondaryContainer,
              fontWeight: FontWeight.w500,
            ),
          ),
        ],
      ),
    );
  }
}
