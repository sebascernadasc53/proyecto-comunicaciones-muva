"""Vehículo EMISOR: genera claves y construye mensajes firmados."""
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, utils
from v2x_common import *


class VehicleSender:
    def __init__(self, curve=DEFAULT_CURVE):
        self.curve = get_curve(curve)
        self._clen = coord_len(self.curve)
        self._priv = ec.generate_private_key(self.curve)
        self.pub = self._priv.public_key()
        # "Certificado" mínimo: la clave pública en formato comprimido (33 B)
        self.cert = self.pub.public_bytes(serialization.Encoding.X962,
                                          serialization.PublicFormat.CompressedPoint)

    def build_message(self, payload: bytes, psid: int = PSID_CAM, gen_time: int | None = None) -> bytes:
        tbs = HDR.pack(PROTOCOL_VERSION, psid, gen_time or now_us(), len(payload)) + payload
        der = self._priv.sign(digest_to_sign(tbs, self.cert), PREHASHED)
        r, s = utils.decode_dss_signature(der)
        return tbs + signer_digest(self.cert) + r.to_bytes(self._clen, "big") + s.to_bytes(self._clen, "big")
