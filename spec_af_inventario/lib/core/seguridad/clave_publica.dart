import 'dart:typed_data';

/// Clave PÚBLICA Ed25519 con la que la app verifica los códigos de activación.
/// La clave privada NO está en la app ni en el repositorio: solo la tiene el autor del sistema
/// (dentro del generador de licencias). Aunque alguien descompile el APK, no puede fabricar códigos.
const String kClavePublicaHex = '638ca76d6204232476e690a3a502a7281f24813e000c8f7b199bbf71a5fb8342';

Uint8List clavePublicaBytes() {
  final out = Uint8List(kClavePublicaHex.length ~/ 2);
  for (var i = 0; i < out.length; i++) {
    out[i] = int.parse(kClavePublicaHex.substring(i * 2, i * 2 + 2), radix: 16);
  }
  return out;
}
