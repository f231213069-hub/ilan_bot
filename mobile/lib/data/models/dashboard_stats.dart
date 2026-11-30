class DashboardStats {
  final int totalCount;
  final int activeCount;
  final int expiredCount;
  final int ceNoExpTotal;
  final int ceNoExpActive;
  final int ceExpTotal;
  final int ceExpActive;
  final int otherTotal;
  final int otherActive;
  final DateTime? lastScrapedAt;

  const DashboardStats({
    this.totalCount = 0,
    this.activeCount = 0,
    this.expiredCount = 0,
    this.ceNoExpTotal = 0,
    this.ceNoExpActive = 0,
    this.ceExpTotal = 0,
    this.ceExpActive = 0,
    this.otherTotal = 0,
    this.otherActive = 0,
    this.lastScrapedAt,
  });

  int get ceTotal => ceNoExpTotal + ceExpTotal;
  int get ceActive => ceNoExpActive + ceExpActive;

  factory DashboardStats.fromJson(Map<String, dynamic> json) {
    int toInt(dynamic v) => int.tryParse(v?.toString() ?? '0') ?? 0;
    return DashboardStats(
      totalCount: toInt(json['total_count']),
      activeCount: toInt(json['active_count']),
      expiredCount: toInt(json['expired_count']),
      ceNoExpTotal: toInt(json['ce_no_exp_total']),
      ceNoExpActive: toInt(json['ce_no_exp_active']),
      ceExpTotal: toInt(json['ce_exp_total']),
      ceExpActive: toInt(json['ce_exp_active']),
      otherTotal: toInt(json['other_total']),
      otherActive: toInt(json['other_active']),
      lastScrapedAt: json['last_scraped_at'] != null
          ? DateTime.tryParse(json['last_scraped_at'].toString())?.toLocal()
          : null,
    );
  }

  Map<String, dynamic> toJson() => {
        'total_count': totalCount,
        'active_count': activeCount,
        'expired_count': expiredCount,
        'ce_no_exp_total': ceNoExpTotal,
        'ce_no_exp_active': ceNoExpActive,
        'ce_exp_total': ceExpTotal,
        'ce_exp_active': ceExpActive,
        'other_total': otherTotal,
        'other_active': otherActive,
        'last_scraped_at': lastScrapedAt?.toIso8601String(),
      };
}
