/// API manzili bilan ishlash.
///
/// Production: PythonAnywhere domeni. Lokal sinov uchun build vaqtida
/// `--dart-define=API_BASE_URL=http://192.168.1.10:8000/api` bering.
class ApiConfig {
  static const String defaultBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'https://s1lent.pythonanywhere.com/api',
  );

  static String baseUrl = defaultBaseUrl;

  /// `http://host:port` ko'rinishidagi manba (rasm URL'lari uchun).
  static String get origin {
    final uri = Uri.tryParse(baseUrl);
    if (uri == null || uri.host.isEmpty) {
      return '';
    }
    final buffer = StringBuffer('${uri.scheme}://${uri.host}');
    if (uri.hasPort) {
      buffer.write(':${uri.port}');
    }
    return buffer.toString();
  }

  /// Backend qaytargan nisbiy rasm yo'lini to'liq URL'ga aylantiradi.
  static String mediaUrl(String? path) {
    if (path == null || path.isEmpty) {
      return '';
    }
    if (path.startsWith('http://') || path.startsWith('https://')) {
      return path;
    }
    final clean = path.startsWith('/') ? path : '/$path';
    return '$origin$clean';
  }
}
