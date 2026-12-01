"""Vehículo RECEPTOR: mantiene certificados conocidos y verifica mensajes."""
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import ec, utils
from v2x_common import *


class VehicleReceiver:
    def __init__(self, curve=DEFAULT_CURVE):
        self.curve = get_curve(curve)
        self._clen = coord_len(self.curve)
        self._sig_len = sig_len(self.curve)
        self.known = {}   # HashedId8 -> (cert_bytes, public_key)

    def learn_certificate(self, cert: bytes):
        pub = ec.EllipticCurvePublicKey.from_encoded_point(self.curve, cert)
        self.known[signer_digest(cert)] = (cert, pub)

    def verify(self, msg: bytes) -> bool:
        try:
            if len(msg) < HDR.size + SIGNER_LEN + self._sig_len:
                return False
            ver, psid, gen_time, plen = HDR.unpack_from(msg)
            if ver != PROTOCOL_VERSION or len(msg) != HDR.size + plen + SIGNER_LEN + self._sig_len:
                return False
            tbs = msg[:HDR.size + plen]
            sid = msg[len(tbs):len(tbs) + SIGNER_LEN]
            sig = msg[len(tbs) + SIGNER_LEN:]
            entry = self.known.get(sid)
            if entry is None:              # certificado desconocido (aquí iría P2PCD)
                return False
            cert, pub = entry
            r, s = int.from_bytes(sig[:self._clen], "big"), int.from_bytes(sig[self._clen:], "big")
            pub.verify(utils.encode_dss_signature(r, s), digest_to_sign(tbs, cert), PREHASHED)
            return True
        except (InvalidSignature, ValueError):
            return False
