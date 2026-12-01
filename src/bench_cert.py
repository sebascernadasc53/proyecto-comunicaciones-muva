"""Paso 3 (benchmark): certificado completo frente a digest.

Mide, para cada modo de SignerIdentifier, el tamaño del mensaje, el coste de construirlo (firma) y
el de parsearlo y verificarlo, y estima la carga de canal (CBR) en ITS-G5 y el número máximo de
vehículos que caben por canal y por CPU con 1 y 10 mensajes por segundo.

Uso:  python src/bench_cert.py [N] [--payload=200]
Las hipótesis del modelo están en las constantes de abajo y en docs/resultados.md.
"""
import math, platform, statistics as st, sys, time
import cryptography
from certificados import *

_nums = [x for x in sys.argv[1:] if x.isdigit()]
N = int(_nums[0]) if _nums else 5000
WARMUP = 200
PAYLOAD_LEN = int(next((x.split("=", 1)[1] for x in sys.argv if x.startswith("--payload=")), 200))

# --- Hipótesis de capa física / MAC (ITS-G5, IEEE 802.11p, canal de 10 MHz) --------------------
RATE_MBPS = 6               # tasa por defecto del canal de control (QPSK 1/2)
T_PREAMBLE_US = 32 + 8      # preámbulo OFDM + campo SIGNAL
T_SYMBOL_US = 8             # símbolo OFDM a 10 MHz
NDBPS = RATE_MBPS * T_SYMBOL_US   # bits de datos por símbolo (48 a 6 Mb/s)
# Cabeceras que no modela el mensaje seguro (bytes): MAC 802.11 (24) + LLC/SNAP (8) + FCS (4)
# + GeoNetworking básica (4) + común (8) + SHB (28) + BTP-B (4)
LOWER_LAYERS = 24 + 8 + 4 + 4 + 8 + 28 + 4
CBR_LIMIT = 0.6             # referencia de canal "cargado" (DCC pasa a restrictivo hacia 0,6)
RATES_HZ = (1, 10)


def airtime_us(frame_bytes: int) -> float:
    bits = 16 + 8 * frame_bytes + 6        # SERVICE + PSDU + tail
    return T_PREAMBLE_US + T_SYMBOL_US * math.ceil(bits / NDBPS)


def medir(fn, n=N, setup=None):
    for _ in range(WARMUP):
        if setup: setup()
        fn()
    t = []
    for _ in range(n):
        if setup: setup()
        a = time.perf_counter_ns(); fn(); t.append(time.perf_counter_ns() - a)
    t.sort()
    return st.median(t) / 1e3, t[n // 20] / 1e3, t[n * 19 // 20] / 1e3


payload = (b"CAM " + bytes(i % 256 for i in range(PAYLOAD_LEN)))[:PAYLOAD_LEN]
tx = CertSender()
m_dig = tx.build_message(payload, signer="digest")
m_crt = tx.build_message(payload, signer="certificate")

hot = CertReceiver(); hot.learn_certificate(tx.cert)
cold = CertReceiver(use_cache=False)
first = CertReceiver()
for r, m in ((hot, m_dig), (hot, m_crt), (cold, m_crt)):
    assert r.verify(m)

print(f"Python {platform.python_version()} | cryptography {cryptography.__version__} | "
      f"{platform.processor() or platform.machine()} | n={N} (+{WARMUP} calentamiento) | payload={PAYLOAD_LEN} B")

res = {
    "firmar (digest)":                 medir(lambda: tx.build_message(payload, signer="digest")),
    "firmar (certificado)":            medir(lambda: tx.build_message(payload, signer="certificate")),
    "verificar digest (cert en caché)": medir(lambda: hot.verify(m_dig)),
    "verificar cert, caché acierta":    medir(lambda: hot.verify(m_crt)),
    "verificar cert, sin caché":        medir(lambda: cold.verify(m_crt)),
    "verificar cert, 1er contacto":     medir(lambda: first.verify(m_crt), setup=first.known.clear),
    # Desglose (sin ECDSA del mensaje)
    "  · HashedId8 del cert (SHA-256)": medir(lambda: signer_digest(tx.cert)),
    "  · validar cert (firma AA+punto)": medir(lambda: cold.validate_certificate(tx.cert)),
}
print("\n=== COSTE POR OPERACIÓN (µs) ===")
print(f"  {'operación':36s} {'mediana':>8s} {'p5':>8s} {'p95':>8s} {'op/s':>8s}")
for k, (med, p5, p95) in res.items():
    print(f"  {k:36s} {med:8.1f} {p5:8.1f} {p95:8.1f} {1e6/med:8.0f}")

t_dig = res["verificar digest (cert en caché)"][0]
t_hot = res["verificar cert, caché acierta"][0]
t_cold = res["verificar cert, sin caché"][0]

# --- Tamaños y tiempo en el aire --------------------------------------------------------------
modes = {"digest": len(m_dig), "certificado": len(m_crt)}
air = {k: airtime_us(v + LOWER_LAYERS) for k, v in modes.items()}
print("\n=== TAMAÑO Y TIEMPO EN EL AIRE (802.11p, 10 MHz, "
      f"{RATE_MBPS} Mb/s, +{LOWER_LAYERS} B de cabeceras inferiores) ===")
for k, v in modes.items():
    print(f"  {k:12s} mensaje seguro={v:4d} B  trama={v + LOWER_LAYERS:4d} B  aire={air[k]:6.0f} µs")
print(f"  El certificado añade {modes['certificado'] - modes['digest']} B "
      f"({(modes['certificado'] / modes['digest'] - 1) * 100:+.0f} % de mensaje, "
      f"{(air['certificado'] / air['digest'] - 1) * 100:+.0f} % de tiempo en el aire)")

# --- Políticas y escalabilidad ----------------------------------------------------------------
# Para cada política: (tiempo medio en el aire por mensaje, coste medio de verificación por mensaje)
# en función de la frecuencia f. "ETSI 1 cert/s": un mensaje por segundo lleva el certificado,
# el resto digest (regla de TS 103 097 / EN 302 637-2 para CAM); con f=1 Hz todos lo llevan.
def politicas(f):
    q = min(1.0, 1 / f)                    # fracción de mensajes con certificado
    return {
        "siempre digest":                  (air["digest"], t_dig),
        "siempre cert (caché)":            (air["certificado"], t_hot),
        "siempre cert (sin caché)":        (air["certificado"], t_cold),
        "ETSI 1 cert/s (caché)":           (q * air["certificado"] + (1 - q) * air["digest"],
                                            q * t_hot + (1 - q) * t_dig),
    }

print(f"\n=== ESCALABILIDAD (CBR = N·f·t_aire; CPU = 1 núcleo dedicado solo a verificar) ===")
print(f"  {'política':26s} {'f':>3s} {'CBR/veh':>8s} {'N canal@'+str(CBR_LIMIT):>11s} "
      f"{'N canal@1':>9s} {'N CPU':>7s}  limita")
for f in RATES_HZ:
    for k, (a, c) in politicas(f).items():
        cbr1 = f * a / 1e6
        n_ch, n_ch1, n_cpu = CBR_LIMIT / cbr1, 1 / cbr1, 1e6 / (f * c)
        lim = "canal" if n_ch < n_cpu else "CPU"
        print(f"  {k:26s} {f:3d} {cbr1*100:7.3f}% {n_ch:11.0f} {n_ch1:9.0f} {n_cpu:7.0f}  {lim}")
