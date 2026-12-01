"""Elementos comunes emisor/receptor (perfil simplificado de ETSI TS 103 097 / IEEE 1609.2).

Algoritmo: ECDSA + SHA-256 sobre NIST P-256 o Brainpool P256r1, las dos curvas de 256 bits
admitidas por TS 103 097 (cláusula 5.3.1) e IEEE 1609.2 (5.3.1, ecdsaNistP256 / ecdsaBrainpoolP256r1).
Hash de firma según 1609.2 5.3.1.2.2:  H( H(datos) || H(identificador_del_firmante) )
Formato del mensaje (simplificado, NO es COER real):
    version(1) | psid(4) | generation_time(8) | len_payload(2) | payload | signer_digest(8) | r(L) | s(L)
    con L = longitud en bytes del orden de la curva (32 para las dos curvas de 256 bits).

Tamaño de la carga útil: CAM_PAYLOAD_LEN = 200 B. Hipótesis: un CAM típico (contenedores básico y
de alta frecuencia, sin contenedor de baja frecuencia) ocupa del orden de 50-100 B en UPER; con
contenedor de baja frecuencia y path history crece a ~200-300 B. Con 200 B de carga útil el mensaje
seguro total es 200 + 15 + 8 + 64 = 287 B, del orden de un CAM firmado con digest real.
"""
import hashlib, struct, time
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, utils

PROTOCOL_VERSION = 3
PSID_CAM = 36                      # ITS-AID de CAM (ver TS 102 965)
CURVES = {                         # nombre corto -> curva de cryptography
    "p256": ec.SECP256R1(),        # NIST P-256 (secp256r1 / prime256v1)
    "bp256": ec.BrainpoolP256R1(), # Brainpool P256r1 (RFC 5639)
}
DEFAULT_CURVE = "p256"
CURVE = CURVES[DEFAULT_CURVE]      # compatibilidad con código que importe CURVE
PREHASHED = ec.ECDSA(utils.Prehashed(hashes.SHA256()))
HDR = struct.Struct(">BIQH")       # version, psid, generation_time(us), len_payload
SIGNER_LEN = 8
CAM_PAYLOAD_LEN = 200              # bytes de carga útil sintética (ver hipótesis arriba)


def get_curve(curve) -> ec.EllipticCurve:
    """Acepta un nombre corto ('p256', 'bp256') o una instancia de ec.EllipticCurve."""
    if isinstance(curve, ec.EllipticCurve):
        return curve
    try:
        return CURVES[curve]
    except KeyError:
        raise ValueError(f"Curva desconocida {curve!r}; opciones: {', '.join(CURVES)}") from None


def coord_len(curve: ec.EllipticCurve) -> int:
    """Bytes de r y de s (longitud del orden de la curva)."""
    return (curve.key_size + 7) // 8


def sig_len(curve: ec.EllipticCurve) -> int:
    return 2 * coord_len(curve)


def synthetic_cam(n: int = CAM_PAYLOAD_LEN) -> bytes:
    """Carga útil sintética de n bytes (contenido determinista; para ECDSA solo importa el tamaño)."""
    head = b"CAM "
    return (head + bytes(i % 256 for i in range(max(0, n - len(head)))))[:n]


def now_us() -> int:
    return int(time.time() * 1_000_000)


def signer_digest(signer_id: bytes) -> bytes:
    """HashedId8: 8 últimos bytes de SHA-256 del 'certificado' (aquí, la clave pública)."""
    return hashlib.sha256(signer_id).digest()[-8:]


def digest_to_sign(tbs: bytes, signer_id: bytes) -> bytes:
    """H( H(tbs) || H(signer) ), como exige 1609.2 5.3.1.2.2."""
    return hashlib.sha256(hashlib.sha256(tbs).digest() + hashlib.sha256(signer_id).digest()).digest()
