import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';

import '../core/constants.dart';

class NotificationService {
  NotificationService._();
  static final NotificationService instance = NotificationService._();

  final FlutterLocalNotificationsPlugin _plugin =
      FlutterLocalNotificationsPlugin();
  bool _initialized = false;

  static const AndroidNotificationChannel _ceChannel =
      AndroidNotificationChannel(
    AppConstants.notificationChannelId,
    AppConstants.notificationChannelName,
    description: AppConstants.notificationChannelDesc,
    importance: Importance.high,
  );

  Future<void> init({bool requestPermission = true}) async {
    if (kIsWeb || !Platform.isAndroid) return;
    if (_initialized) return;

    const androidSettings =
        AndroidInitializationSettings('@mipmap/ic_launcher');
    const settings = InitializationSettings(android: androidSettings);

    await _plugin.initialize(settings: settings);

    final androidPlugin = _plugin.resolvePlatformSpecificImplementation<
        AndroidFlutterLocalNotificationsPlugin>();
    await androidPlugin?.createNotificationChannel(_ceChannel);

    if (requestPermission) {
      await androidPlugin?.requestNotificationsPermission();
    }

    _initialized = true;
  }

  Future<void> showNewCeIlanNotification({
    required String id,
    required String title,
    required String institution,
  }) async {
    if (kIsWeb || !Platform.isAndroid) return;
    await init(requestPermission: false);

    final notificationId = id.hashCode & 0x7fffffff;
    final cleanInstitution =
        institution.trim().isEmpty ? 'Yeni PC Müh. İlanı' : institution.trim();

    final details = NotificationDetails(
      android: AndroidNotificationDetails(
        _ceChannel.id,
        _ceChannel.name,
        channelDescription: _ceChannel.description,
        importance: Importance.high,
        priority: Priority.high,
        styleInformation: BigTextStyleInformation(
          title,
          contentTitle: 'Yeni PC Müh. İlanı • $cleanInstitution',
        ),
      ),
    );

    await _plugin.show(
      id: notificationId,
      title: 'Yeni PC Müh. İlanı • $cleanInstitution',
      body: title,
      notificationDetails: details,
      payload: id,
    );
  }

  Future<void> showMultipleNewCeIlanlarNotification({
    required int count,
    required String latestTitle,
    required String latestInstitution,
  }) async {
    if (kIsWeb || !Platform.isAndroid) return;
    await init(requestPermission: false);

    final body = latestInstitution.trim().isNotEmpty
        ? '$latestInstitution: $latestTitle'
        : latestTitle;

    final details = NotificationDetails(
      android: AndroidNotificationDetails(
        _ceChannel.id,
        _ceChannel.name,
        channelDescription: _ceChannel.description,
        importance: Importance.high,
        priority: Priority.high,
        styleInformation: BigTextStyleInformation(
          body,
          contentTitle: '$count Yeni PC Müh. İlanı Yayınlandı',
        ),
      ),
    );

    await _plugin.show(
      id: 4531001,
      title: '$count Yeni PC Müh. İlanı Yayınlandı',
      body: body,
      notificationDetails: details,
    );
  }
}
