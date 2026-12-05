import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_image_compress/flutter_image_compress.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';

import '../providers.dart';
import '../theme.dart';

/// Reduz a fotografia no telemóvel antes de enviar: ≤ 1280 px, JPEG 80% (AG-06 §7).
Future<Uint8List?> compressPhoto(String path) =>
    FlutterImageCompress.compressWithFile(path, minWidth: 1280, minHeight: 1280, quality: 80);

class DiagnosisScreen extends ConsumerStatefulWidget {
  const DiagnosisScreen({super.key});

  @override
  ConsumerState<DiagnosisScreen> createState() => _DiagnosisScreenState();
}

class _DiagnosisScreenState extends ConsumerState<DiagnosisScreen> {
  String? _message;
  bool _busy = false;

  Future<void> _capture(ImageSource source) async {
    final photo = await ImagePicker().pickImage(source: source);
    if (photo == null) return;
    setState(() {
      _busy = true;
      _message = null;
    });
    try {
      final bytes = await compressPhoto(photo.path) ?? await photo.readAsBytes();
      final result = await ref.read(apiProvider).uploadDiagnosis(bytes);
      final pest = (result['pest'] as Map?)?['name'];
      setState(
        () => _message = result['status'] == 'pending_review' || pest == null
            ? 'Fotografia recebida. Um técnico vai revê-la e avisamos quando houver resposta.'
            : 'Resultado provável: $pest. Veja os cuidados antes de agir.',
      );
    } on DioException {
      setState(() => _message = 'Sem rede. Tente enviar quando tiver ligação.');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(24),
      children: [
        const Text('Fotografe a folha ou o fruto com sintomas, de perto e com boa luz.'),
        const SizedBox(height: 24),
        SizedBox(
          height: 96,
          child: FilledButton.icon(
            onPressed: _busy ? null : () => _capture(ImageSource.camera),
            icon: const Icon(Icons.photo_camera, size: 32),
            label: const Text('Tirar fotografia', style: TextStyle(fontSize: 18)),
          ),
        ),
        const SizedBox(height: 12),
        OutlinedButton.icon(
          onPressed: _busy ? null : () => _capture(ImageSource.gallery),
          icon: const Icon(Icons.photo_library_outlined),
          label: const Text('Escolher da galeria'),
        ),
        if (_busy)
          const Padding(
            padding: EdgeInsets.all(24),
            child: Center(child: CircularProgressIndicator()),
          ),
        if (_message != null)
          Card(
            color: AiColors.nevoa,
            child: Padding(padding: const EdgeInsets.all(16), child: Text(_message!)),
          ),
      ],
    );
  }
}
