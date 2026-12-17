import 'package:geolocator/geolocator.dart';

class GpsException implements Exception {
  final String mensaje;
  GpsException(this.mensaje);
  @override
  String toString() => mensaje;
}

/// Lee coordenadas con el receptor GPS del dispositivo (no requiere datos móviles).
class GpsService {
  static Future<String> obtener() async {
    if (!await Geolocator.isLocationServiceEnabled()) {
      throw GpsException('El GPS está desactivado. Actívelo en los ajustes del teléfono.');
    }
    var permiso = await Geolocator.checkPermission();
    if (permiso == LocationPermission.denied) {
      permiso = await Geolocator.requestPermission();
    }
    if (permiso == LocationPermission.denied || permiso == LocationPermission.deniedForever) {
      throw GpsException('Permiso de ubicación denegado. Conceda el permiso en los ajustes de la app.');
    }
    final pos = await Geolocator.getCurrentPosition(
      locationSettings: const LocationSettings(
        accuracy: LocationAccuracy.high,
        timeLimit: Duration(seconds: 40),
      ),
    );
    return '${pos.latitude.toStringAsFixed(6)},${pos.longitude.toStringAsFixed(6)}';
  }
}
