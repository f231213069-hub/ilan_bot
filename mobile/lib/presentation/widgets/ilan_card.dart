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

  Widget _buildStatusPill() {
    if (!ilan.isActive) {
      return const _StatusPill(
        text: 'SÜRESİ DOLDU',
        fg: Color(0xFF64748B),
        bg: Color(0xFFF1F5F9),
      );
    }
    if (ilan.isUrgent) {
      final days = ilan.remainingDays ?? 0;
      return _StatusPill(
        text: days == 0 ? 'SON GÜN' : 'SON $days GÜN',
        fg: const Color(0xFFDC2626),
        bg: const Color(0xFFFEE2E2),
      );
    }
    return const _StatusPill(
      text: 'AKTİF',
      fg: Color(0xFF15803D),
      bg: Color(0xFFDCFCE7),
    );
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final dateFmt = DateFormat('dd.MM.yyyy');
    final deadlineStr =
        ilan.deadline != null ? dateFmt.format(ilan.deadline!) : 'Belirtilmemiş';

    // Öne çıkan etiketleri birleştir
    final List<String> displayTags = [
      ilan.categoryTag,
      ...ilan.tags.where((t) => t != ilan.categoryTag),
    ];

    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(15),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Üst satır: Kurum Monogram + Kurum Adı + Durum Rozeti
              Row(
                crossAxisAlignment: CrossAxisAlignment.center,
                children: [
                  Container(
                    width: 40,
                    height: 40,
                    alignment: Alignment.center,
                    decoration: BoxDecoration(
                      color: cs.primary.withValues(alpha: isDark ? 0.2 : 0.1),
                      borderRadius: BorderRadius.circular(11),
                    ),
                    child: Text(
                      ilan.initials,
                      style: TextStyle(
                        color: cs.primary,
                        fontWeight: FontWeight.w800,
                        fontSize: 13.5,
                      ),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      ilan.institution,
                      style: TextStyle(
                        fontSize: 12.5,
                        fontWeight: FontWeight.w700,
                        color: cs.primary,
                        height: 1.25,
                      ),
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                  const SizedBox(width: 8),
                  _buildStatusPill(),
                ],
              ),
              const SizedBox(height: 11),

              // İlan Başlığı
              Text(
                ilan.title,
                style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w700,
                  color: cs.onSurface,
                  height: 1.32,
                  letterSpacing: -0.2,
                ),
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
              ),
              const SizedBox(height: 11),

              // Bilgi Rozetleri
              Wrap(
                spacing: 6,
                runSpacing: 6,
                children: [
                  for (final tag in displayTags.take(3))
                    _ModernChip(
                      label: tag,
                      highlight: tag == 'SBP' ||
                          tag == '4001' ||
                          tag == '4531 / Müh.',
                    ),
                  if (ilan.kpssBadgeText != null)
                    _ModernChip(
                      label: ilan.kpssBadgeText!,
                      icon: Icons.school_outlined,
                    ),
                  if (ilan.ydsRequirement != null &&
                      ilan.ydsRequirement != 'YDS Yok')
                    _ModernChip(
                      label: ilan.ydsRequirement!,
                      icon: Icons.translate_rounded,
                    ),
                  if (ilan.quota != null)
                    _ModernChip(
                      label: '${ilan.quota} Kadro',
                      icon: Icons.people_outline_rounded,
                    ),
                ],
              ),
              const SizedBox(height: 12),
              Divider(
                height: 1,
                thickness: 1,
                color: cs.outlineVariant.withValues(alpha: 0.6),
              ),
              const SizedBox(height: 10),

              // Alt bilgi satırı: Son Başvuru + Resmi Domain etiketi
              Row(
                children: [
                  Icon(
                    Icons.calendar_today_rounded,
                    size: 13.5,
                    color: ilan.isUrgent
                        ? const Color(0xFFDC2626)
                        : cs.onSurfaceVariant,
                  ),
                  const SizedBox(width: 5),
                  Text(
                    'Son: $deadlineStr',
                    style: TextStyle(
                      fontSize: 12,
                      color: ilan.isUrgent
                          ? const Color(0xFFDC2626)
                          : cs.onSurfaceVariant,
                      fontWeight:
                          ilan.isUrgent ? FontWeight.w700 : FontWeight.w500,
                    ),
                  ),
                  const Spacer(),
                  Icon(
                    Icons.verified_outlined,
                    size: 13.5,
                    color: cs.primary,
                  ),
                  const SizedBox(width: 4),
                  Flexible(
                    child: Text(
                      ilan.officialDomainLabel,
                      style: TextStyle(
                        fontSize: 11.5,
                        color: cs.onSurfaceVariant,
                        fontWeight: FontWeight.w600,
                      ),
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                  const SizedBox(width: 2),
                  Icon(
                    Icons.chevron_right_rounded,
                    size: 18,
                    color: cs.onSurfaceVariant,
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

class _StatusPill extends StatelessWidget {
  final String text;
  final Color fg;
  final Color bg;

  const _StatusPill({
    required this.text,
    required this.fg,
    required this.bg,
  });

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: isDark ? fg.withValues(alpha: 0.2) : bg,
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(
        text,
        style: TextStyle(
          color: isDark ? Colors.white : fg,
          fontSize: 10,
          fontWeight: FontWeight.w800,
          letterSpacing: 0.2,
        ),
      ),
    );
  }
}

class _ModernChip extends StatelessWidget {
  final String label;
  final IconData? icon;
  final bool highlight;

  const _ModernChip({
    required this.label,
    this.icon,
    this.highlight = false,
  });

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    final bg = highlight
        ? cs.primary.withValues(alpha: isDark ? 0.25 : 0.1)
        : (isDark ? const Color(0xFF1E293B) : const Color(0xFFF1F5F9));
    final fg = highlight ? cs.primary : cs.onSurfaceVariant;

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (icon != null) ...[
            Icon(icon, size: 12.5, color: fg),
            const SizedBox(width: 4),
          ],
          Text(
            label,
            style: TextStyle(
              fontSize: 11.5,
              color: fg,
              fontWeight: highlight ? FontWeight.w700 : FontWeight.w600,
            ),
          ),
        ],
      ),
    );
  }
}
