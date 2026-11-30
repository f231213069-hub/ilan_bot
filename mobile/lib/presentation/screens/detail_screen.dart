import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../data/models/ilan.dart';
import 'webview_screen.dart';

class DetailScreen extends StatelessWidget {
  final Ilan ilan;

  const DetailScreen({super.key, required this.ilan});

  Future<void> _openExternal(BuildContext context, String url) async {
    final uri = Uri.parse(url);
    if (!await launchUrl(uri, mode: LaunchMode.externalApplication)) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Bağlantı açılamadı: $url')),
        );
      }
    }
  }

  void _openInApp(BuildContext context, String url, String title) {
    final isPdf = url.toLowerCase().endsWith('.pdf');
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => InAppDocumentScreen(
          title: title,
          url: url,
          isPdf: isPdf,
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final summary = ilan.summaryJson;
    final officialUrl = ilan.officialUrl;
    final appUrl = ilan.applicationUrl;
    final notes = (summary['notlar'] as List<dynamic>?)
            ?.map((e) => e.toString())
            .toList() ??
        const [];

    return Scaffold(
      appBar: AppBar(
        title: const Text('İlan Detayı'),
        actions: [
          IconButton(
            tooltip: 'Resmi Siteyi Tarayıcıda Aç',
            icon: const Icon(Icons.open_in_new_rounded),
            onPressed: () => _openExternal(context, officialUrl),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(14, 6, 14, 28),
        children: [
          // 1. Üst Başlık Kartı
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: cs.surface,
              borderRadius: BorderRadius.circular(18),
              border: Border.all(color: cs.outlineVariant),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Container(
                      width: 44,
                      height: 44,
                      alignment: Alignment.center,
                      decoration: BoxDecoration(
                        color: cs.primary.withValues(alpha: 0.12),
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: Text(
                        ilan.initials,
                        style: TextStyle(
                          color: cs.primary,
                          fontWeight: FontWeight.w800,
                          fontSize: 15,
                        ),
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Text(
                        ilan.institution,
                        style: TextStyle(
                          color: cs.primary,
                          fontWeight: FontWeight.w700,
                          fontSize: 14,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Text(
                  ilan.title,
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.w800,
                    color: cs.onSurface,
                    height: 1.3,
                    letterSpacing: -0.3,
                  ),
                ),
                if (notes.isNotEmpty) ...[
                  const SizedBox(height: 12),
                  for (final n in notes)
                    Padding(
                      padding: const EdgeInsets.only(top: 4),
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Icon(Icons.check_circle_rounded,
                              size: 16, color: cs.primary),
                          const SizedBox(width: 6),
                          Expanded(
                            child: Text(
                              n,
                              style: TextStyle(
                                fontSize: 12.5,
                                color: cs.onSurfaceVariant,
                                fontWeight: FontWeight.w500,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                ],
              ],
            ),
          ),
          const SizedBox(height: 12),

          // 2. Doğrudan Resmi Kurum & Kariyer Kapısı Aksiyon Butonları (Sıfır Reklam!)
          FilledButton.icon(
            style: FilledButton.styleFrom(
              minimumSize: const Size.fromHeight(48),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14),
              ),
            ),
            icon: const Icon(Icons.verified_rounded, size: 19),
            label: Text(
              'Resmi Kurum Sitesine Git (${ilan.officialDomainLabel})',
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
            ),
            onPressed: () => _openExternal(context, officialUrl),
          ),
          if (appUrl != null && appUrl != officialUrl) ...[
            const SizedBox(height: 8),
            OutlinedButton.icon(
              style: OutlinedButton.styleFrom(
                minimumSize: const Size.fromHeight(46),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(14),
                ),
              ),
              icon: const Icon(Icons.login_rounded, size: 18),
              label: const Text('Başvuru Portalı (Kariyer Kapısı / e-Devlet)'),
              onPressed: () => _openExternal(context, appUrl),
            ),
          ],
          const SizedBox(height: 8),
          TextButton.icon(
            icon: const Icon(Icons.web_asset_rounded, size: 17),
            label: const Text('Resmi Sayfayı Uygulama İçinde Önizle'),
            onPressed: () => _openInApp(context, officialUrl, ilan.institution),
          ),

          const SizedBox(height: 10),

          // 3. Kriter Özeti Kartları
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: cs.surface,
              borderRadius: BorderRadius.circular(18),
              border: Border.all(color: cs.outlineVariant),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Başvuru Şartları & Özet',
                  style: TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w800,
                    color: cs.onSurface,
                  ),
                ),
                const SizedBox(height: 12),
                _DetailTile(
                  icon: Icons.people_alt_outlined,
                  label: 'Kontenjan',
                  value: summary['kontenjan']?.toString() ??
                      (ilan.quota != null ? '${ilan.quota} Kişi' : 'İlan metninde'),
                ),
                _DetailTile(
                  icon: Icons.school_outlined,
                  label: 'KPSS Şartı',
                  value: summary['kpss_sarti']?.toString() ?? 'Belirtilmemiş',
                ),
                _DetailTile(
                  icon: Icons.translate_rounded,
                  label: 'YDS / Yabancı Dil',
                  value: summary['yds_sarti']?.toString() ?? 'Belirtilmemiş / Yok',
                ),
                _DetailTile(
                  icon: Icons.work_outline_rounded,
                  label: 'Deneyim / Statü',
                  value: summary['deneyim_durumu']?.toString() ?? 'Belirtilmemiş',
                ),
                _DetailTile(
                  icon: Icons.date_range_rounded,
                  label: 'Başvuru Tarihleri',
                  value: summary['basvuru_tarihleri']?.toString() ?? 'Belirtilmemiş',
                ),
                _DetailTile(
                  icon: Icons.how_to_reg_outlined,
                  label: 'Başvuru Yeri',
                  value: summary['basvuru_sekli']?.toString() ?? 'Kurum resmi sitesi',
                ),
                _DetailTile(
                  icon: Icons.quiz_outlined,
                  label: 'Sınav / Mülakat',
                  value: summary['sinav_mulakat']?.toString() ?? 'İlan metninde',
                  isLast: true,
                ),
              ],
            ),
          ),

          // 4. Reklamsız Tam İlan Metni (Doğrudan Okuma)
          if (ilan.rawText.trim().isNotEmpty) ...[
            const SizedBox(height: 14),
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: cs.surface,
                borderRadius: BorderRadius.circular(18),
                border: Border.all(color: cs.outlineVariant),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Icon(Icons.description_outlined,
                          size: 18, color: cs.primary),
                      const SizedBox(width: 6),
                      Text(
                        'Tam İlan Metni (Reklamsız)',
                        style: TextStyle(
                          fontSize: 15,
                          fontWeight: FontWeight.w800,
                          color: cs.onSurface,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  SelectableText(
                    ilan.rawText.trim(),
                    style: TextStyle(
                      fontSize: 13.5,
                      height: 1.55,
                      color: cs.onSurface.withValues(alpha: 0.9),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _DetailTile extends StatelessWidget {
  final IconData icon;
  final String label;
  final String value;
  final bool isLast;

  const _DetailTile({
    required this.icon,
    required this.label,
    required this.value,
    this.isLast = false,
  });

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 8),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(icon, size: 18, color: cs.primary),
              const SizedBox(width: 10),
              SizedBox(
                width: 118,
                child: Text(
                  label,
                  style: TextStyle(
                    fontSize: 12.5,
                    fontWeight: FontWeight.w600,
                    color: cs.onSurfaceVariant,
                  ),
                ),
              ),
              Expanded(
                child: Text(
                  value,
                  style: TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                    color: cs.onSurface,
                  ),
                ),
              ),
            ],
          ),
        ),
        if (!isLast)
          Divider(
            height: 1,
            thickness: 1,
            color: cs.outlineVariant.withValues(alpha: 0.5),
          ),
      ],
    );
  }
}
