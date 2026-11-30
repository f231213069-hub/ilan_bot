import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../data/models/ilan.dart';
import 'webview_screen.dart';

class DetailScreen extends StatelessWidget {
  final Ilan ilan;

  const DetailScreen({super.key, required this.ilan});

  Future<void> _openExternal(String url) async {
    final uri = Uri.parse(url);
    if (await canLaunchUrl(uri)) {
      await launchUrl(uri, mode: LaunchMode.externalApplication);
    }
  }

  @override
  Widget build(BuildContext context) {
    final summary = ilan.summaryJson;
    final notes = (summary['notlar'] as List<dynamic>?)
            ?.map((e) => e.toString())
            .toList() ??
        const [];

    return Scaffold(
      appBar: AppBar(
        title: const Text('İlan Detayı'),
        actions: [
          IconButton(
            tooltip: 'Tarayıcıda Aç',
            icon: const Icon(Icons.open_in_new),
            onPressed: () => _openExternal(ilan.sourceUrl),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(
            ilan.institution,
            style: Theme.of(context).textTheme.labelLarge?.copyWith(
                  color: Theme.of(context).colorScheme.primary,
                  fontWeight: FontWeight.bold,
                ),
          ),
          const SizedBox(height: 6),
          Text(
            ilan.title,
            style: Theme.of(context)
                .textTheme
                .titleLarge
                ?.copyWith(fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 16),

          // Madde Madde Özet Kartı
          Card(
            margin: EdgeInsets.zero,
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Kısa ve Net Özet',
                    style: Theme.of(context)
                        .textTheme
                        .titleMedium
                        ?.copyWith(fontWeight: FontWeight.bold),
                  ),
                  const Divider(height: 20),
                  _SummaryRow('Kontenjan',
                      summary['kontenjan']?.toString() ?? 'Belirtilmemiş'),
                  _SummaryRow('KPSS Şartı',
                      summary['kpss_sarti']?.toString() ?? 'Belirtilmemiş'),
                  _SummaryRow('YDS Şartı',
                      summary['yds_sarti']?.toString() ?? 'Belirtilmemiş'),
                  _SummaryRow('Deneyim Durumu',
                      summary['deneyim_durumu']?.toString() ?? 'Belirtilmemiş'),
                  _SummaryRow('Başvuru Şekli',
                      summary['basvuru_sekli']?.toString() ?? 'Belirtilmemiş'),
                  _SummaryRow(
                      'Başvuru Tarihleri',
                      summary['basvuru_tarihleri']?.toString() ??
                          'Belirtilmemiş'),
                  _SummaryRow('Sınav / Mülakat',
                      summary['sinav_mulakat']?.toString() ?? 'Belirtilmemiş'),
                  if (notes.isNotEmpty) ...[
                    const SizedBox(height: 8),
                    for (final n in notes)
                      Padding(
                        padding: const EdgeInsets.only(top: 4),
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Text('• '),
                            Expanded(child: Text(n)),
                          ],
                        ),
                      ),
                  ],
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),

          // Orijinal İlan / PDF Butonları
          Row(
            children: [
              Expanded(
                child: FilledButton.icon(
                  icon: const Icon(Icons.article_outlined),
                  label: const Text('Uygulama İçi Aç'),
                  onPressed: () {
                    final targetUrl = ilan.pdfUrl ?? ilan.sourceUrl;
                    final isPdf = ilan.pdfUrl != null ||
                        targetUrl.toLowerCase().endsWith('.pdf');
                    Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) => InAppDocumentScreen(
                          title: ilan.title,
                          url: targetUrl,
                          isPdf: isPdf,
                        ),
                      ),
                    );
                  },
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: OutlinedButton.icon(
                  icon: const Icon(Icons.open_in_browser),
                  label: const Text('Orijinal Kaynak'),
                  onPressed: () => _openExternal(ilan.sourceUrl),
                ),
              ),
            ],
          ),

          if (ilan.rawText.isNotEmpty) ...[
            const SizedBox(height: 20),
            ExpansionTile(
              title: const Text('Ham İlan Metni'),
              children: [
                Padding(
                  padding: const EdgeInsets.all(12),
                  child: SelectableText(
                    ilan.rawText,
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ),
              ],
            ),
          ],
        ],
      ),
    );
  }
}

class _SummaryRow extends StatelessWidget {
  final String label;
  final String value;

  const _SummaryRow(this.label, this.value);

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 5),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 130,
            child: Text(
              label,
              style: Theme.of(context).textTheme.bodySmall?.copyWith(
                    fontWeight: FontWeight.w600,
                    color: Theme.of(context).colorScheme.onSurfaceVariant,
                  ),
            ),
          ),
          Expanded(
            child: Text(
              value,
              style: Theme.of(context).textTheme.bodyMedium,
            ),
          ),
        ],
      ),
    );
  }
}
