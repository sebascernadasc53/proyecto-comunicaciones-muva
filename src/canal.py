"""Hipótesis de capa física / MAC (ITS-G5, IEEE 802.11p, canal de 10 MHz) compartidas por
`bench_cert.py` y `escalabilidad.py`: tiempo en el aire de una trama y carga de canal (CBR)."""
import math

RATE_MBPS = 6               # tasa por defecto del canal de control (QPSK 1/2)
T_PREAMBLE_US = 32 + 8      # preámbulo OFDM + campo SIGNAL
T_SYMBOL_US = 8             # símbolo OFDM a 10 MHz
NDBPS = RATE_MBPS * T_SYMBOL_US   # bits de datos por símbolo (48 a 6 Mb/s)
# Cabeceras que no modela el mensaje seguro (bytes): MAC 802.11 (24) + LLC/SNAP (8) + FCS (4)
# + GeoNetworking básica (4) + común (8) + SHB (28) + BTP-B (4)
LOWER_LAYERS = 24 + 8 + 4 + 4 + 8 + 28 + 4
CBR_LIMIT = 0.6             # referencia de canal "cargado" (DCC pasa a restrictivo hacia 0,6)


def airtime_us(frame_bytes: int) -> float:
    """Tiempo en el aire (µs) de una trama 802.11p de frame_bytes bytes (PSDU)."""
    bits = 16 + 8 * frame_bytes + 6        # SERVICE + PSDU + tail
    return T_PREAMBLE_US + T_SYMBOL_US * math.ceil(bits / NDBPS)


def n_canal(msg_bytes: int, f_hz: float, cbr: float = CBR_LIMIT) -> float:
    """Vehículos que caben en un canal antes de alcanzar el CBR dado, si cada uno emite f_hz
    mensajes seguros de msg_bytes bytes (sin contar cabeceras inferiores)."""
    return cbr / (f_hz * airtime_us(msg_bytes + LOWER_LAYERS) / 1e6)
