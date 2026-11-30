import 'package:flutter/material.dart';
import 'package:webview_flutter/webview_flutter.dart';

class InAppDocumentScreen extends StatefulWidget {
  final String title;
  final String url;
  final bool isPdf;

  const InAppDocumentScreen({
    super.key,
    required this.title,
    required this.url,
    required this.isPdf,
  });

  @override
  State<InAppDocumentScreen> createState() => _InAppDocumentScreenState();
}

class _InAppDocumentScreenState extends State<InAppDocumentScreen> {
  late final WebViewController _webController;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    final targetUrl = widget.isPdf
        ? 'https://docs.google.com/gview?embedded=true&url=${Uri.encodeComponent(widget.url)}'
        : widget.url;

    _webController = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setNavigationDelegate(
        NavigationDelegate(
          onPageFinished: (_) {
            if (mounted) setState(() => _loading = false);
          },
        ),
      )
      ..loadRequest(Uri.parse(targetUrl));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(
          widget.title,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
        ),
      ),
      body: Stack(
        children: [
          WebViewWidget(controller: _webController),
          if (_loading) const Center(child: CircularProgressIndicator()),
        ],
      ),
    );
  }
}
