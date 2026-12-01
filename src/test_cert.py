"""Paso 4 (pruebas): mensajes con digest y con certificado completo."""
from certificados import *

tx = CertSender()
print(f"Certificado sintético: {len(tx.cert)} B (HashedId8 = {tx.hid.hex()})")
assert len(tx.cert) == CERT_LEN

payload = b"CAM: lat=42.2406 lon=-8.7207 v=13.9 m/s"
m_dig = tx.build_message(payload, signer="digest")
m_crt = tx.build_message(payload, signer="certificate")
print(f"Mensaje con digest: {len(m_dig)} B | con certificado: {len(m_crt)} B "
      f"(+{len(m_crt) - len(m_dig)} B)")

# 1) Receptor sin el certificado: el digest no basta, el certificado completo sí (y queda en caché)
rx = CertReceiver()
assert not rx.verify(m_dig), "Digest de un certificado desconocido debe rechazarse"
assert rx.verify(m_crt), "Mensaje con certificado de una AA de confianza debe verificar"
assert rx.verify(m_dig), "Tras recibir el certificado, el digest debe verificar"
print("Digest desconocido rechazado; certificado completo aceptado y cacheado; digest aceptado después: OK")

# 2) Caché desactivada (validación completa en cada mensaje)
assert CertReceiver(use_cache=False).verify(m_crt)

# 3) Alterar un bit en cualquier posición invalida el mensaje (en ambos modos)
for nombre, msg in (("digest", m_dig), ("certificado", m_crt)):
    for cache in (True, False):
        r = CertReceiver(use_cache=cache)
        r.learn_certificate(tx.cert)
        fallos = 0
        for i in range(len(msg) * 8):
            t = bytearray(msg); t[i // 8] ^= 1 << (i % 8)
            fallos += r.verify(bytes(t))
        print(f"  {nombre:11s} caché={cache!s:5s}: {len(msg)*8} alteraciones de 1 bit -> {fallos} aceptadas")
        assert fallos == 0

# 4) Certificado alterado dentro de un mensaje no puede envenenar la caché
r = CertReceiver()
t = bytearray(m_crt); t[len(t) - SIG_LEN - 5] ^= 1           # bit en la firma de la AA
assert not r.verify(bytes(t)) and not r.known

# 5) Emisor certificado por una AA que no es de confianza
intruso = CertSender(aa=Authority())
assert not rx.verify(intruso.build_message(b"x", signer="certificate")), "AA desconocida debe rechazarse"

# 6) PSID no autorizado por el certificado
assert not rx.verify(tx.build_message(payload, signer="certificate", psid=99))
print("AA no confiable y PSID no autorizado: rechazados. TODO OK")
