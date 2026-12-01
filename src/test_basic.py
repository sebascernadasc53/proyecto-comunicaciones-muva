"""Paso 1: firmar, verificar y comprobar que alterar UN bit invalida el mensaje (para cada curva)."""
from sender import VehicleSender
from receiver import VehicleReceiver
from v2x_common import CURVES, synthetic_cam

for nombre in CURVES:
    print(f"--- Curva {nombre} ({CURVES[nombre].name}) ---")
    tx, rx = VehicleSender(nombre), VehicleReceiver(nombre)
    rx.learn_certificate(tx.cert)

    msg = tx.build_message(synthetic_cam())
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
    otro = VehicleSender(nombre)
    assert not rx.verify(otro.build_message(b"x")), "Certificado desconocido debe rechazarse"
    print("Emisor no registrado: rechazado.")

# Cruce de curvas: un mensaje firmado con una curva no debe verificar con la clave de la otra
a, b = list(CURVES)
tx = VehicleSender(a)
rx = VehicleReceiver(b)
try:
    rx.learn_certificate(tx.cert)       # el punto de una curva no suele pertenecer a la otra
    assert not rx.verify(tx.build_message(synthetic_cam()))
except ValueError:
    pass
print(f"Mensaje {a} con receptor {b}: rechazado. TODO OK")
