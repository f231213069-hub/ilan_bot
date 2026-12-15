class Ilan {
  final String id;
  final String title;
  final String institution;
  final String source;
  final String sourceUrl;
  final String? pdfUrl;
  final DateTime publishDate;
  final DateTime? deadline;
  final DateTime? createdAt;
  final bool isActive;
  final bool isCeEligible;
  final bool isSharedPool;
  final bool requiresExperience;
  final String categoryTag;
  final List<String> tags;
  final String? kpssType;
  final double? minKpssScore;
  final String? ydsRequirement;
  final int? quota;
  final Map<String, dynamic> summaryJson;
  final String rawText;

  const Ilan({
    required this.id,
    required this.title,
    required this.institution,
    required this.source,
    required this.sourceUrl,
    this.pdfUrl,
    required this.publishDate,
    this.deadline,
    this.createdAt,
    required this.isActive,
    required this.isCeEligible,
    required this.isSharedPool,
    required this.requiresExperience,
    required this.categoryTag,
    required this.tags,
    this.kpssType,
    this.minKpssScore,
    this.ydsRequirement,
    this.quota,
    required this.summaryJson,
    required this.rawText,
  });

  static const _nonCivilServiceSources = {
    'iskur_kurum_disi',
    'belediyeler',
    'kamu_bankalari',
    'tubitak_savunma',
    'yok_akademik',
  };
  static final _workerTitle = RegExp(
    r'\bisci(?:si|ler(?:i)?|lik|nin|ye|yi|den|leri[nm]e)?\b|\b4\s*/\s*d\b',
  );
  static final _otherEmploymentTitle = RegExp(
    r'\b(?:ogretim\s+(?:uyesi|elemani|gorevlisi)|arastirma\s+gorevlisi|'
    r'uzman\s+erbas|sozlesmeli\s+er)\b',
  );
  static final _workerRecruitment = RegExp(
    r'\bisci(?:si)?\s+(?:statusunde\s+(?:\d+\s+)?(?:personel\s+)?)?'
    r'(?:alim(?:i|ina|inda|inin)?|alinacak(?:tir)?|alacaktir)\b',
  );
  static final _laborContractRecruitment = RegExp(
    r"\b4857\s+sayili\s+(?:is\s+)?kanun(?:u['’]?na|a)\s+(?:gore|tabi)\b\s*\)?\s*"
    r'(?:belirsiz\s+sureli\s+)?(?:is\s+(?:sozlesmesi|akdi)\s+yapil|personel\s+istihdam\s+edil)',
  );
  static const _turkishLetters = {
    'ı': 'i',
    'ş': 's',
    'ğ': 'g',
    'ü': 'u',
    'ö': 'o',
    'ç': 'c',
    '\u0307': '',
  };
  static final _turkishLetter = RegExp('[${_turkishLetters.keys.join()}]');

  static String _normalizeTurkish(String text) => text
      .replaceAll('İ', 'i')
      .toLowerCase()
      .replaceAllMapped(_turkishLetter, (match) => _turkishLetters[match[0]]!);

  bool get isCivilServiceRecruitment {
    // Eski Supabase ve Hive kayıtlarında işçi etiketi her zaman bulunmuyor.
    final normalizedTitle = _normalizeTurkish(title);
    if (_nonCivilServiceSources.contains(source) ||
        title.trim() == '404' ||
        _workerTitle.hasMatch(normalizedTitle) ||
        _otherEmploymentTitle.hasMatch(normalizedTitle) ||
        _workerTitle
            .hasMatch(_normalizeTurkish('$categoryTag ${tags.join(' ')}'))) {
      return false;
    }

    final normalizedText = _normalizeTurkish(rawText);
    return !_workerRecruitment.hasMatch(normalizedText) &&
        !_laborContractRecruitment.hasMatch(normalizedText);
  }

  bool get isUrgent {
    if (!isActive || deadline == null) return false;
    final now = DateTime.now();
    final today = DateTime(now.year, now.month, now.day);
    final diff = deadline!.difference(today).inDays;
    return diff >= 0 && diff <= 3;
  }

  int? get remainingDays {
    if (deadline == null) return null;
    final now = DateTime.now();
    final today = DateTime(now.year, now.month, now.day);
    return deadline!.difference(today).inDays;
  }

  String? get kpssBadgeText {
    if (kpssType == null && minKpssScore == null) return null;
    if (kpssType != null && minKpssScore != null) {
      return '$kpssType ${minKpssScore!.toStringAsFixed(0)}+';
    }
    return kpssType ?? '${minKpssScore!.toStringAsFixed(0)}+ KPSS';
  }

  /// Asla reklamlı memurlar.net'e gitmez; doğrudan resmi .gov.tr / .edu.tr / .bel.tr linkini döner.
  String get officialUrl {
    final fromSummary = summaryJson['resmi_ilan_url']?.toString();
    if (fromSummary != null &&
        fromSummary.isNotEmpty &&
        !fromSummary.contains('memurlar.net')) {
      return fromSummary;
    }
    if (pdfUrl != null &&
        pdfUrl!.isNotEmpty &&
        !pdfUrl!.contains('memurlar.net')) {
      return pdfUrl!;
    }
    if (!sourceUrl.contains('memurlar.net')) {
      return sourceUrl;
    }
    final app = applicationUrl;
    if (app != null && app.isNotEmpty) return app;
    return 'https://isealimkariyerkapisi.cbiko.gov.tr';
  }

  String? get applicationUrl {
    final app = summaryJson['basvuru_url']?.toString();
    if (app != null && app.isNotEmpty) return app;
    if (rawText.toLowerCase().contains('kariyer kapısı')) {
      return 'https://isealimkariyerkapisi.cbiko.gov.tr';
    }
    return null;
  }

  String get officialDomainLabel {
    try {
      final host = Uri.parse(officialUrl).host.replaceFirst('www.', '');
      if (host.isNotEmpty) return host;
    } catch (_) {}
    return 'Resmi Site';
  }

  String get initials {
    final words = institution
        .replaceAll(RegExp(r'^(T\.C\.|TC)\s*', caseSensitive: false), '')
        .split(RegExp(r'\s+'))
        .where((w) => w.isNotEmpty)
        .toList();
    if (words.isEmpty) return 'Kİ';
    if (words.length == 1) {
      final w = words[0];
      return w.substring(0, w.length >= 2 ? 2 : 1).toUpperCase();
    }
    return '${words[0][0]}${words[1][0]}'.toUpperCase();
  }

  factory Ilan.fromJson(Map<String, dynamic> json) {
    return Ilan(
      id: json['id']?.toString() ?? '',
      title: json['title']?.toString() ?? '',
      institution: json['institution']?.toString() ?? '',
      source: json['source']?.toString() ?? '',
      sourceUrl: json['source_url']?.toString() ?? '',
      pdfUrl: json['pdf_url']?.toString(),
      publishDate: DateTime.tryParse(json['publish_date']?.toString() ?? '') ??
          DateTime.now(),
      deadline: json['deadline'] != null
          ? DateTime.tryParse(json['deadline'].toString())
          : null,
      createdAt: json['created_at'] != null
          ? DateTime.tryParse(json['created_at'].toString())
          : null,
      isActive: json['is_active'] == true,
      isCeEligible: json['is_ce_eligible'] == true,
      isSharedPool: json['is_shared_pool'] == true,
      requiresExperience: json['requires_experience'] == true,
      categoryTag: json['category_tag']?.toString() ?? 'Diger',
      tags:
          (json['tags'] as List<dynamic>?)?.map((e) => e.toString()).toList() ??
              const [],
      kpssType: json['kpss_type']?.toString(),
      minKpssScore: json['min_kpss_score'] != null
          ? double.tryParse(json['min_kpss_score'].toString())
          : null,
      ydsRequirement: json['yds_requirement']?.toString(),
      quota:
          json['quota'] != null ? int.tryParse(json['quota'].toString()) : null,
      summaryJson: (json['summary_json'] is Map<String, dynamic>)
          ? Map<String, dynamic>.from(json['summary_json'])
          : <String, dynamic>{},
      rawText: json['raw_text']?.toString() ?? '',
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'title': title,
        'institution': institution,
        'source': source,
        'source_url': sourceUrl,
        'pdf_url': pdfUrl,
        'publish_date': publishDate.toIso8601String(),
        'deadline': deadline?.toIso8601String(),
        'created_at': createdAt?.toIso8601String(),
        'is_active': isActive,
        'is_ce_eligible': isCeEligible,
        'is_shared_pool': isSharedPool,
        'requires_experience': requiresExperience,
        'category_tag': categoryTag,
        'tags': tags,
        'kpss_type': kpssType,
        'min_kpss_score': minKpssScore,
        'yds_requirement': ydsRequirement,
        'quota': quota,
        'summary_json': summaryJson,
        'raw_text': rawText,
      };
}
