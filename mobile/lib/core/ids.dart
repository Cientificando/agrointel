import 'dart:math';

final Random _random = Random.secure();

/// UUID v4 gerado no telemóvel (ADR-003): o registo tem identidade antes de existir rede.
String uuidV4() {
  final bytes = List<int>.generate(16, (_) => _random.nextInt(256));
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  final hex = bytes.map((b) => b.toRadixString(16).padLeft(2, '0')).join();
  return '${hex.substring(0, 8)}-${hex.substring(8, 12)}-${hex.substring(12, 16)}-'
      '${hex.substring(16, 20)}-${hex.substring(20)}';
}

/// Normaliza um telemóvel angolano para +2449XXXXXXXX (igual ao servidor, ADR-009).
String? normalizePhone(String raw) {
  var digits = raw.replaceAll(RegExp(r'[\s\-()]'), '');
  if (digits.startsWith('00')) digits = '+${digits.substring(2)}';
  if (RegExp(r'^9\d{8}$').hasMatch(digits)) digits = '+244$digits';
  if (RegExp(r'^2449\d{8}$').hasMatch(digits)) digits = '+$digits';
  return RegExp(r'^\+2449\d{8}$').hasMatch(digits) ? digits : null;
}
