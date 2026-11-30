class Ilan {
  final String id;
  final String title;
  final String institution;
  final String source;
  final String sourceUrl;
  final String? pdfUrl;
  final DateTime publishDate;
  final DateTime? deadline;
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

  /// Son 3 gün uyarısı kontrolü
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
      return '$kpssType - ${minKpssScore!.toStringAsFixed(0)}+';
    }
    return kpssType ?? '${minKpssScore!.toStringAsFixed(0)}+';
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
      isActive: json['is_active'] == true,
      isCeEligible: json['is_ce_eligible'] == true,
      isSharedPool: json['is_shared_pool'] == true,
      requiresExperience: json['requires_experience'] == true,
      categoryTag: json['category_tag']?.toString() ?? 'Diger',
      tags: (json['tags'] as List<dynamic>?)
              ?.map((e) => e.toString())
              .toList() ??
          const [],
      kpssType: json['kpss_type']?.toString(),
      minKpssScore: json['min_kpss_score'] != null
          ? double.tryParse(json['min_kpss_score'].toString())
          : null,
      ydsRequirement: json['yds_requirement']?.toString(),
      quota: json['quota'] != null
          ? int.tryParse(json['quota'].toString())
          : null,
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
