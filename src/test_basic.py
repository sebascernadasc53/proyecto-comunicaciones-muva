"""Paso 1: firmar, verificar y comprobar que alterar UN bit invalida el mensaje."""
from sender import VehicleSender
from receiver import VehicleReceiver

tx, rx = VehicleSender(), VehicleReceiver()
rx.learn_certificate(tx.cert)

msg = tx.build_message(b"CAM: lat=42.2406 lon=-8.7207 v=13.9 m/s")
assert rx.verify(msg), "El mensaje íntegro debe verificar"
print(f"Mensaje íntegro ({len(msg)} B): OK")

# Prueba exhaustiva: invertir cada uno de los bits del mensaje, uno a uno
fallos = 0
for i in range(len(msg) * 8):
    t = bytearray(msg); t[i // 8] ^= 1 << (i % 8)
    if rx.verify(bytes(t)):
        fallos += 1; print("¡Bit", i, "alterado y AÚN verifica!")
print(f"{len(msg)*8} alteraciones de 1 bit probadas -> {fallos} aceptadas")
assert fallos == 0

# Emisor desconocido
otro = VehicleSender()
assert not rx.verify(otro.build_message(b"x")), "Certificado desconocido debe rechazarse"
print("Emisor no registrado: rechazado. TODO OK")
