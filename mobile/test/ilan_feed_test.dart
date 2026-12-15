import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kpss_ilan_takip/core/theme.dart';
import 'package:kpss_ilan_takip/data/models/ilan.dart';
import 'package:kpss_ilan_takip/presentation/screens/home_screen.dart';
import 'package:kpss_ilan_takip/providers/ilan_providers.dart';

class _FakeIlanlarNotifier extends IlanlarNotifier {
  _FakeIlanlarNotifier(this._items);
  final List<Ilan> _items;

  @override
  Future<List<Ilan>> build() async => _items;

  @override
  Future<void> refresh() async {
    state = AsyncData(_items);
  }
}

Ilan ilanFrom(Map<String, Object?> fields) => Ilan.fromJson({
      'id': fields['id'] ?? 'id-${fields['title']}',
      'institution': 'Örnek Kurum',
      'publish_date': '2026-12-07',
      'source': 'memurlar_net',
      'is_active': true,
      ...fields,
    });

void main() {
  test('Untyped worker ads and legacy worker tags are excluded', () {
    for (final fields in [
      {'title': 'Belediye geçici İŞÇİ alacak'},
      {'title': 'Kurum personel alımı (4 / D)'},
      {'title': 'Büro personeli', 'source': 'iskur_kurum_disi'},
      {
        'title': 'Kurum personel alımı',
        'tags': ['İşçi', '4/B']
      },
      {
        'title': 'Personel alımı',
        'raw_text': 'İşçi statüsünde 10 personel alınacaktır.',
      },
      {
        'title': 'Uzman personel alımı',
        'raw_text':
            'Belirsiz süreli (4857 sayılı İş Kanununa göre) iş sözleşmesi yapılır.',
      },
      {'title': 'Üniversite Öğretim Üyesi Alım İlanı'},
    ]) {
      expect(ilanFrom(fields).isCivilServiceRecruitment, isFalse);
    }
  });

  test('A civil service role can mention prior worker experience', () {
    final ilan = ilanFrom({
      'title': 'Üniversite sözleşmeli bilişim personeli alacak',
      'raw_text':
          'İşçi statüsünde bilişim personeli olarak geçtiği belgelenen hizmet süreleri dikkate alınır.',
    });
    expect(ilan.isCivilServiceRecruitment, isTrue);
  });

  testWidgets(
    'Tab 1 shows strictly PC Müh. ads and Tab 2 shows strictly Diğer Memur ads',
    (tester) async {
      await tester.binding.setSurfaceSize(const Size(360, 740));
      addTearDown(() => tester.binding.setSurfaceSize(null));

      final sampleAds = [
        ilanFrom({
          'id': 'ce-1',
          'title': 'Bilişim personeli alımı',
          'is_ce_eligible': true,
          'is_active': true,
          'tags': ['SBP'],
        }),
        ilanFrom({
          'id': 'other-1',
          'title': 'Zabıta memuru alımı',
          'is_ce_eligible': false,
          'is_active': false,
        }),
      ];

      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            allIlanlarProvider.overrideWith(
              () => _FakeIlanlarNotifier(sampleAds),
            ),
          ],
          child: MaterialApp(theme: AppTheme.light, home: const HomeScreen()),
        ),
      );
      await tester.pumpAndSettle();

      // Tab 1 (PC Müh. İlanları): strictly isCeEligible == true
      expect(find.text('1 ilan'), findsOneWidget);
      expect(find.text('1 aktif başvuru'), findsOneWidget);
      expect(find.text('Bilişim personeli alımı'), findsOneWidget);
      expect(find.text('Zabıta memuru alımı'), findsNothing);

      // Switch to Tab 2 (Diğer Memur İlanları): strictly isCeEligible == false
      await tester.tap(find.text('Diğer Memur İlanları'));
      await tester.pumpAndSettle();

      expect(find.text('1 ilan'), findsOneWidget);
      expect(find.text('0 aktif başvuru'), findsOneWidget);
      expect(find.text('Bilişim personeli alımı'), findsNothing);
      expect(find.text('Zabıta memuru alımı'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );
}
