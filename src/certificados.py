"""Paso 4: certificado sintético y SignerIdentifier (digest o certificado completo).

Modelo simplificado inspirado en IEEE 1609.2 (cláusula 6.4) y ETSI TS 103 097 (cláusula 7.2).
NO es COER real, pero los campos y tamaños se han elegido para parecerse a un certificado de
autorización (AT) explícito de P-256, que en COER ocupa en torno a 130-150 B.

Certificado sintético (131 B):
    version(1) | tipo(1) | issuer HashedId8(8) | id(1) | cracaId(3) | crlSeries(2)
    | validez: inicio Time32(4) + tipo_duración(1) + duración(2)
    | appPermissions: n(1) + n·psid(4)            (n = 2: CAM y DENM -> 9 B)
    | verifyKey: tag(1) + punto comprimido(33)
    | firma del emisor (AA): tag(1) + r(32) + s(32)
  tbsCertificate = todo menos la firma (66 B).  HashedId8(cert) = 8 últimos bytes de SHA-256(cert).
  La AA firma H( H(tbsCertificate) || H(cert_AA) ), igual que en los mensajes (1609.2 5.3.1.2.2).

Mensaje seguro (amplía el formato de v2x_common con el CHOICE SignerIdentifier de 1609.2 6.3.24):
    version(1) | psid(4) | generation_time(8) | len_payload(2) | payload
    | signer_tag(1) | signer | r(32) | s(32)
  signer_tag = 0x80 -> digest:      HashedId8 (8 B)
  signer_tag = 0x81 -> certificate: SequenceOfCertificate con un elemento: 0x01 0x01 + cert (2 + 131 B)

Cadena de confianza simplificada: la AA es directamente el ancla de confianza del receptor
(en un despliegue real habría AA -> RCA y la cadena de la AA se valida una vez y se cachea).
"""
import struct, time
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, utils
from v2x_common import *
from sender import VehicleSender
from receiver import VehicleReceiver

PSID_DENM = 37
TAG_DIGEST, TAG_CERT = 0x80, 0x81
SIG_LEN = 64                             # r(32) + s(32), P-256
SEQ_OF_ONE = b"\x01\x01"                 # COER: longitud de la cuenta (1 B) + cuenta = 1
TAI_2004_UNIX = 1072915200               # 2004-01-01 en tiempo Unix (se ignoran segundos intercalares)
DURATION_HOURS = 0x84                    # tag CHOICE Duration.hours

CERT_HDR = struct.Struct(">BB8sB3sHIBH")  # version, tipo, issuer, id, cracaId, crlSeries, inicio, tipo_dur, dur
CERT_PSIDS = (PSID_CAM, PSID_DENM)
_PERM = struct.Struct(">B" + "I" * len(CERT_PSIDS))
KEY_LEN = 1 + 33                         # tag + punto comprimido
SIGF_LEN = 1 + SIG_LEN                   # tag + r + s
TBS_CERT_LEN = CERT_HDR.size + _PERM.size + KEY_LEN
CERT_LEN = TBS_CERT_LEN + SIGF_LEN       # 131 B


def time32(unix_s: float) -> int:
    return int(unix_s) - TAI_2004_UNIX


def _rs(der: bytes) -> bytes:
    r, s = utils.decode_dss_signature(der)
    return r.to_bytes(32, "big") + s.to_bytes(32, "big")


def _der(sig: bytes) -> bytes:
    return utils.encode_dss_signature(int.from_bytes(sig[:32], "big"), int.from_bytes(sig[32:], "big"))


class Authority:
    """Autoridad de autorización (AA) sintética: emite certificados AT a los vehículos."""

    def __init__(self):
        self._priv = ec.generate_private_key(CURVE)
        self.pub = self._priv.public_key()
        # "Certificado" de la AA = su clave pública comprimida; actúa como ancla de confianza.
        self.cert = self.pub.public_bytes(serialization.Encoding.X962,
                                          serialization.PublicFormat.CompressedPoint)
        self.hid = signer_digest(self.cert)

    def issue(self, pub: ec.EllipticCurvePublicKey, valid_hours: int = 168, psids=CERT_PSIDS) -> bytes:
        point = pub.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.CompressedPoint)
        tbs = (CERT_HDR.pack(3, 0, self.hid, 0, b"\x00\x00\x00", 0,
                             time32(time.time()) - 60, DURATION_HOURS, valid_hours)
               + _PERM.pack(len(psids), *psids)
               + b"\x82" + point)
        sig = self._priv.sign(digest_to_sign(tbs, self.cert), PREHASHED)
        return tbs + b"\x80" + _rs(sig)


_default_aa = None


def default_authority() -> Authority:
    global _default_aa
    if _default_aa is None:
        _default_aa = Authority()
    return _default_aa


class CertSender(VehicleSender):
    """Emisor con certificado sintético de 131 B; elige digest o certificado completo por mensaje."""

    def __init__(self, aa: Authority | None = None):
        super().__init__()
        self.aa = aa or default_authority()
        self.cert = self.aa.issue(self.pub)
        self.hid = signer_digest(self.cert)

    def build_message(self, payload: bytes, signer: str = "digest",
                      psid: int = PSID_CAM, gen_time: int | None = None) -> bytes:
        tbs = HDR.pack(PROTOCOL_VERSION, psid, gen_time or now_us(), len(payload)) + payload
        if signer == "digest":
            sid = bytes([TAG_DIGEST]) + self.hid
        elif signer == "certificate":
            sid = bytes([TAG_CERT]) + SEQ_OF_ONE + self.cert
        else:
            raise ValueError("signer debe ser 'digest' o 'certificate'")
        der = self._priv.sign(digest_to_sign(tbs, self.cert), PREHASHED)
        return tbs + sid + _rs(der)


class CertReceiver(VehicleReceiver):
    """Receptor con anclas de confianza (AA) y caché de certificados ya validados.

    use_cache=False obliga a validar el certificado en cada mensaje (caso "frío", peor caso).
    """

    def __init__(self, anchors=None, use_cache: bool = True):
        super().__init__()
        aas = anchors if anchors is not None else [default_authority()]
        self.anchors = {a.hid: (a.cert, a.pub) for a in aas}
        self.use_cache = use_cache
        self.known = {}   # HashedId8 -> (cert, pub, inicio, fin, psids)

    # --- certificados -------------------------------------------------------------------
    def validate_certificate(self, cert: bytes):
        """Parsea y valida un certificado: emisor conocido y firma de la AA. Devuelve la entrada o None."""
        if len(cert) != CERT_LEN:
            return None
        ver, typ, issuer, _id, _craca, _crl, start, dtag, dur = CERT_HDR.unpack_from(cert)
        if ver != 3 or typ != 0 or dtag != DURATION_HOURS:
            return None
        anchor = self.anchors.get(issuer)
        if anchor is None:
            return None
        n, *psids = _PERM.unpack_from(cert, CERT_HDR.size)
        k = CERT_HDR.size + _PERM.size
        if n != len(psids) or cert[k] != 0x82 or cert[TBS_CERT_LEN] != 0x80:
            return None
        aa_cert, aa_pub = anchor
        tbs = cert[:TBS_CERT_LEN]
        aa_pub.verify(_der(cert[TBS_CERT_LEN + 1:]), digest_to_sign(tbs, aa_cert), PREHASHED)
        pub = ec.EllipticCurvePublicKey.from_encoded_point(CURVE, cert[k + 1:TBS_CERT_LEN])
        return cert, pub, start, start + 3600 * dur, frozenset(psids)

    def learn_certificate(self, cert: bytes) -> bool:
        try:
            entry = self.validate_certificate(cert)
        except (InvalidSignature, ValueError):
            return False
        if entry:
            self.known[signer_digest(cert)] = entry
        return entry is not None

    def _entry_for_cert(self, cert: bytes):
        if self.use_cache:
            entry = self.known.get(signer_digest(cert))
            if entry is not None and entry[0] == cert:      # acierto: sin segunda verificación ECDSA
                return entry
        entry = self.validate_certificate(cert)
        if entry is not None and self.use_cache:
            self.known[signer_digest(cert)] = entry
        return entry

    # --- mensajes -----------------------------------------------------------------------
    def verify(self, msg: bytes) -> bool:
        try:
            if len(msg) < HDR.size + 1 + SIGNER_LEN + SIG_LEN:
                return False
            ver, psid, gen_time, plen = HDR.unpack_from(msg)
            if ver != PROTOCOL_VERSION:
                return False
            p = HDR.size + plen
            tbs, tag = msg[:p], msg[p:p + 1]
            if tag == b"\x80" and len(msg) == p + 1 + SIGNER_LEN + SIG_LEN:
                entry = self.known.get(msg[p + 1:p + 1 + SIGNER_LEN])  # fallo -> aquí iría P2PCD
            elif (tag == b"\x81" and len(msg) == p + 3 + CERT_LEN + SIG_LEN
                  and msg[p + 1:p + 3] == SEQ_OF_ONE):
                entry = self._entry_for_cert(msg[p + 3:p + 3 + CERT_LEN])
            else:
                return False
            if entry is None:
                return False
            cert, pub, start, end, psids = entry
            if psid not in psids or not start <= time32(gen_time / 1e6) < end:
                return False
            pub.verify(_der(msg[-SIG_LEN:]), digest_to_sign(tbs, cert), PREHASHED)
            return True
        except (InvalidSignature, ValueError):
            return False
