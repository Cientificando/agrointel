/// Configuração de compilação. O URL da API define-se com
/// `flutter run --dart-define=API_URL=https://api.agrointel.ao`.
const String apiUrl = String.fromEnvironment('API_URL', defaultValue: 'http://10.0.2.2:8000');
