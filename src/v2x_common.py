"""Elementos comunes emisor/receptor (perfil simplificado de ETSI TS 103 097 / IEEE 1609.2).

Algoritmo: ECDSA NIST P-256 + SHA-256 (cláusula 4.2 de TS 103 097, 5.3.1 de 1609.2).
Hash de firma según 1609.2 5.3.1.2.2:  H( H(datos) || H(identificador_del_firmante) )
Formato del mensaje (simplificado, NO es COER real):
    version(1) | psid(4) | generation_time(8) | len_payload(2) | payload | signer_digest(8) | r(32) | s(32)
"""
import hashlib, struct, time
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, utils

PROTOCOL_VERSION = 3
PSID_CAM = 36                      # ITS-AID de CAM (ver TS 102 965)
CURVE = ec.SECP256R1()             # NIST P-256
PREHASHED = ec.ECDSA(utils.Prehashed(hashes.SHA256()))
HDR = struct.Struct(">BIQH")       # version, psid, generation_time(us), len_payload
SIGNER_LEN, SIG_LEN = 8, 64


def now_us() -> int:
    return int(time.time() * 1_000_000)


def signer_digest(signer_id: bytes) -> bytes:
    """HashedId8: 8 últimos bytes de SHA-256 del 'certificado' (aquí, la clave pública)."""
    return hashlib.sha256(signer_id).digest()[-8:]


def digest_to_sign(tbs: bytes, signer_id: bytes) -> bytes:
    """H( H(tbs) || H(signer) ), como exige 1609.2 5.3.1.2.2."""
    return hashlib.sha256(hashlib.sha256(tbs).digest() + hashlib.sha256(signer_id).digest()).digest()
