"""Verificación por lotes de ECDSA (P-256): modelo analítico validado con un recuento de operaciones.

`cryptography` (y OpenSSL) no ofrecen verificación por lotes de ECDSA, así que no se puede medir
directamente. Este módulo implementa en Python puro, con contadores de operaciones, los dos
procedimientos sobre NIST P-256:

  * Verificación individual, imitando la estrategia de OpenSSL (`ecp_nistz256`):
        u1·G con tabla precalculada del punto base (ventanas fijas de 7 bits, sin duplicaciones)
        u2·Q con ventana con signo de 5 bits (≈ 255 duplicaciones + 52 sumas)
  * Verificación por lotes aleatorizada ("small exponents test", Bellare-Garay-Rabin 1998), en la
    variante ECDSA* de Antipa et al. (2005) en la que el receptor dispone del punto R_i completo
    (IEEE 1609.2 permite enviar r como punto comprimido: EccP256CurvePoint compressed-y-0/1):
        (Σ z_i·e_i·w_i)·G + Σ_i (z_i·r_i·w_i)·Q_i − Σ_i z_i·R_i  ==  O
    con w_i = s_i⁻¹ mod n, z_1 = 1 y, para i ≥ 2, z_i elegidos por el receptor de forma uniforme e
    independiente en {1, …, 2¹²⁸ − 1} (ver `coeficiente_lote`). La suma multiescalar se hace con
    el método de cubos de Pippenger; si varios mensajes del lote son del mismo emisor sus
    coeficientes de Q se suman. Cada R_i comprimido cuesta además una raíz cuadrada en F_p
    (exponenciación, ~ 266 M).

Cota de aceptación falsa. P-256 tiene orden primo n (cofactor 1) y `decompress` comprueba que R_i
está en la curva, así que el error D_i de una firma inválida (el término que deja de anularse) es
un punto ≠ O de orden n. Si la firma j ≥ 2 es inválida, fijados todos los demás coeficientes la
ecuación se cumple para, como mucho, un valor de z_j mod n; como 2¹²⁸ < n, los 2¹²⁸ − 1 valores
posibles son distintos mod n y la probabilidad de aceptar es ≤ 1/(2¹²⁸ − 1) ≈ 2⁻¹²⁸. Si la única
firma inválida es la 1 (z_1 = 1), la suma es D_1 ≠ O y el lote se rechaza siempre. (Hasta el
10/12/2026 se usaba `getrandbits(128) | 1`: solo 2¹²⁷ valores impares, cota 2⁻¹²⁷.)

Punto R. ECDSA define r = x(R) mod n, y en P-256 n < p, así que x(R) puede valer r o r + n
(esto último con probabilidad ≈ (p − n)/p ≈ 2⁻¹²⁸). Por eso el receptor descomprime el punto
a partir de la coordenada x transmitida (`Firma.xR`, que es lo que lleva un EccP256CurvePoint
compressed-y-0/1 en `rSig`), no a partir de r, y comprueba después que x(R) mod n == r.

La unidad de coste es la multiplicación en F_p (M), contando un cuadrado como una multiplicación.
El cociente  M_individual · n / M_lote(n)  es la aceleración teórica por lotes de la parte de curva
elíptica; `escalabilidad.py` la aplica al tiempo medido con OpenSSL. Las operaciones en el campo
escalar (inversos s⁻¹ mod n) se ignoran en ambos casos: son baratas y se pueden agrupar con el truco
de Montgomery.

Este código es un modelo: es lento (Python puro) y NO es de tiempo constante. No usar en producción.
"""
import hashlib, random
from dataclasses import dataclass

# --- Parámetros de NIST P-256 (FIPS 186-4 / SEC 2) ----------------------------------------------
P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
A = P - 3
B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
GX = 0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296
GY = 0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5
G = (GX, GY)


class Contador:
    """Cuenta multiplicaciones en F_p (los cuadrados cuentan como multiplicaciones)."""

    def __init__(self):
        self.m = 0

    def mul(self, a, b):
        self.m += 1
        return a * b % P


CNT = Contador()
mul = CNT.mul
INF = None   # punto en el infinito (en coordenadas jacobianas)


# --- Aritmética en coordenadas jacobianas (X, Y, Z) ~ (X/Z², Y/Z³), a = -3 --------------------
def dbl(p):
    if p is INF:
        return INF
    X, Y, Z = p
    if Y == 0:
        return INF
    d = mul(Z, Z)                                   # dbl-2001-b
    g = mul(Y, Y)
    b = mul(X, g)
    al = 3 * mul(X - d, X + d) % P
    X3 = (mul(al, al) - 8 * b) % P
    Z3 = ((mul(Y + Z, Y + Z) - g - d)) % P
    Y3 = (mul(al, 4 * b - X3) - 8 * mul(g, g)) % P
    return (X3, Y3, Z3)


def add(p, q):
    """Suma general jacobiana + jacobiana (add-2007-bl, 11M + 5S)."""
    if p is INF:
        return q
    if q is INF:
        return p
    X1, Y1, Z1 = p
    X2, Y2, Z2 = q
    z1z1, z2z2 = mul(Z1, Z1), mul(Z2, Z2)
    u1, u2 = mul(X1, z2z2), mul(X2, z1z1)
    s1, s2 = mul(mul(Y1, Z2), z2z2), mul(mul(Y2, Z1), z1z1)
    if u1 == u2:
        return dbl(p) if s1 == s2 else INF
    h = (u2 - u1) % P
    i = mul(2 * h, 2 * h)
    j = mul(h, i)
    r = 2 * (s2 - s1) % P
    v = mul(u1, i)
    X3 = (mul(r, r) - j - 2 * v) % P
    Y3 = (mul(r, v - X3) - 2 * mul(s1, j)) % P
    Z3 = mul((mul(Z1 + Z2, Z1 + Z2) - z1z1 - z2z2) % P, h)
    return (X3, Y3, Z3)


def add_affine(p, q):
    """Suma mixta jacobiana + afín (madd-2007-bl, 7M + 4S). q = (x, y) afín o None."""
    if q is None:
        return p
    if p is INF:
        return (q[0], q[1], 1)
    X1, Y1, Z1 = p
    x2, y2 = q
    z1z1 = mul(Z1, Z1)
    u2 = mul(x2, z1z1)
    s2 = mul(mul(y2, Z1), z1z1)
    if X1 == u2:
        return dbl(p) if Y1 == s2 else INF
    h = (u2 - X1) % P
    hh = mul(h, h)
    i = 4 * hh % P
    j = mul(h, i)
    r = 2 * (s2 - Y1) % P
    v = mul(X1, i)
    X3 = (mul(r, r) - j - 2 * v) % P
    Y3 = (mul(r, v - X3) - 2 * mul(Y1, j)) % P
    Z3 = (mul(Z1 + h, Z1 + h) - z1z1 - hh) % P
    return (X3, Y3, Z3)


def neg_affine(q):
    return (q[0], (-q[1]) % P)


def neg(p):
    return INF if p is INF else (p[0], (-p[1]) % P, p[2])


def to_affine(p):
    """Sin contar: se usa solo fuera de las rutas medidas (precálculos y comprobaciones)."""
    if p is INF:
        return None
    X, Y, Z = p
    zi = pow(Z, -1, P)
    return (X * zi * zi % P, Y * zi * zi * zi % P)


def is_inf(p):
    return p is INF or p[2] % P == 0


def on_curve(q):
    x, y = q
    return (y * y - (x * x * x + A * x + B)) % P == 0


def decompress(x, y_bit):
    """Punto comprimido -> afín. Raíz cuadrada en F_p (p ≡ 3 mod 4): una exponenciación, contada."""
    rhs = (mul(mul(x, x), x) + A * x + B) % P
    y = _pow_counted(rhs, (P + 1) // 4)
    if mul(y, y) != rhs:
        raise ValueError("x no está en la curva")
    if y & 1 != y_bit:
        y = P - y
    return (x, y)


def _pow_counted(b, e):
    r = 1
    for bit in bin(e)[2:]:
        r = mul(r, r)
        if bit == "1":
            r = mul(r, b)
    return r


# --- Multiplicaciones escalares --------------------------------------------------------------
def _signed_digits(k, w):
    """Recodificación con signo en base 2^w: dígitos en [-2^(w-1), 2^(w-1)], de menor a mayor peso."""
    out, half, full = [], 1 << (w - 1), 1 << w
    while k:
        d = k & (full - 1)
        if d > half:
            d -= full
        out.append(d)
        k = (k - d) >> w
    return out


class FixedBase:
    """Tabla precalculada para k·G (como ecp_nistz256: ventanas de 7 bits con dígitos con signo).
    Para cada ventana j se guardan d·2^(7j)·G afín, d = 1..64. Coste por k·G: ~37 sumas mixtas."""

    W = 7

    def __init__(self, base=G, bits=256):
        guardado = CNT.m
        self.tab = []
        win = (base[0], base[1], 1)
        for _ in range(bits // self.W + 2):
            row, acc = [], INF
            for _d in range(1 << (self.W - 1)):
                acc = add(acc, win)
                row.append(to_affine(acc))
            self.tab.append(row)
            for _ in range(self.W):
                win = dbl(win)
        CNT.m = guardado          # el precálculo es único y se hace fuera de línea: no se cuenta

    def mul(self, k):
        acc = INF
        for j, d in enumerate(_signed_digits(k % N, self.W)):
            if d:
                q = self.tab[j][abs(d) - 1]
                acc = add_affine(acc, q if d > 0 else neg_affine(q))
        return acc


def var_mul(k, q, w=5):
    """k·Q con ventana con signo de w bits (precálculo de 1..2^(w-1) múltiplos en jacobianas)."""
    qj = (q[0], q[1], 1)
    pre = [qj]                                     # pre[i] = (i+1)·Q
    for _ in range((1 << (w - 1)) - 1):
        pre.append(add_affine(pre[-1], q))
    digits = _signed_digits(k % N, w)
    acc = INF
    for d in reversed(digits):
        for _ in range(w):
            acc = dbl(acc)
        if d:
            acc = add(acc, pre[abs(d) - 1] if d > 0 else neg(pre[abs(d) - 1]))
    return acc


def pippenger(terms, c=None):
    """Σ k_i·P_i con el método de cubos (Pippenger / "bucket method"), dígitos con signo.
    terms: lista de (k, punto afín). Devuelve un punto jacobiano."""
    terms = [(k % N, p) for k, p in terms if k % N]
    if not terms:
        return INF
    if c is None:
        c = mejor_ventana(len(terms))
    digs = [_signed_digits(k, c) for k, _ in terms]
    nwin = max(len(d) for d in digs)
    acc = INF
    for j in reversed(range(nwin)):
        for _ in range(c):
            acc = dbl(acc)
        buckets = [INF] * (1 << (c - 1))
        for (k, p), d in zip(terms, digs):
            dj = d[j] if j < len(d) else 0
            if dj:
                buckets[abs(dj) - 1] = add_affine(buckets[abs(dj) - 1], p if dj > 0 else neg_affine(p))
        run, tot = INF, INF                 # Σ b·B_b con sumas acumuladas
        for b in reversed(buckets):
            run = add(run, b)
            tot = add(tot, run)
        acc = add(acc, tot)
    return acc


def mejor_ventana(n):
    """Ventana aproximadamente óptima de Pippenger para n términos de 256 bits."""
    if n < 4:
        return 3
    return max(3, min(16, int(round(n.bit_length() * 0.69)) + 1))


# --- ECDSA -----------------------------------------------------------------------------------
@dataclass
class Firma:
    e: int            # hash del mensaje como entero (ya reducido a 256 bits)
    r: int
    s: int
    q: tuple          # clave pública del emisor (afín)
    R: tuple | None = None        # punto R completo (si se transmite, como en ECDSA*)
    y_bit: int | None = None      # paridad de y de R (forma comprimida de 1609.2)
    xR: int | None = None         # coordenada x de R transmitida (r o r + n); None => se supone r


_FB = None


def fixed_base():
    global _FB
    if _FB is None:
        _FB = FixedBase()
    return _FB


def verificar_individual(f: Firma) -> bool:
    """ECDSA estándar: x(u1·G + u2·Q) mod n == r."""
    if not (0 < f.r < N and 0 < f.s < N):
        return False
    w = pow(f.s, -1, N)
    u1, u2 = f.e * w % N, f.r * w % N
    X = add(fixed_base().mul(u1), var_mul(u2, f.q))
    if is_inf(X):
        return False
    X1, _, Z = X
    # Comparación proyectiva sin invertir: r·Z² == X (como hace OpenSSL)
    return mul(f.r, mul(Z, Z)) == X1 % P or (f.r + N < P and mul(f.r + N, mul(Z, Z)) == X1 % P)


Z_BITS = 128


def coeficiente_lote(rng) -> int:
    """z uniforme en {1, …, 2^128 − 1}: 2^128 − 1 valores distintos mod n (2^128 < n)."""
    return rng.randrange(1, 1 << Z_BITS)


def x_de_R(f: "Firma") -> int:
    """Coordenada x de R tal como llega en rSig. Si no se dio, se supone x(R) = r (falla en el
    caso x(R) = r + n, que solo se puede resolver con la x completa)."""
    return f.r if f.xR is None else f.xR


def verificar_lote(firmas, rng=random.SystemRandom(), descomprimir=True) -> bool:
    """Prueba de exponentes pequeños sobre la ecuación de ECDSA* (R_i conocidos)."""
    g_coef = 0
    q_coef = {}
    r_terms = []
    for i, f in enumerate(firmas):
        if not (0 < f.r < N and 0 < f.s < N):
            return False
        if descomprimir:
            x = x_de_R(f)
            if not 0 <= x < P:
                return False
            try:
                R = decompress(x, f.y_bit)
            except ValueError:
                return False
        else:
            R = f.R
            if R is None or not on_curve(R):
                return False
        if R[0] % N != f.r:
            return False
        z = 1 if i == 0 else coeficiente_lote(rng)
        w = pow(f.s, -1, N)
        g_coef = (g_coef + z * f.e * w) % N
        q_coef[f.q] = (q_coef.get(f.q, 0) + z * f.r * w) % N
        r_terms.append((N - z, R))           # −z·R
    total = add(fixed_base().mul(g_coef), pippenger(list((k, q) for q, k in q_coef.items()) + r_terms))
    return is_inf(total)


def contar(fn, *a, **kw):
    """Ejecuta fn y devuelve (resultado, multiplicaciones en F_p consumidas)."""
    m0 = CNT.m
    r = fn(*a, **kw)
    return r, CNT.m - m0


# --- Firmas reales generadas con `cryptography` ----------------------------------------------
def firmas_reales(n, emisores=None, payload=b"CAM" * 66, seed=1):
    """Genera n firmas ECDSA P-256 reales con `cryptography` y las convierte a `Firma`, añadiendo
    la paridad de y de R (lo que en 1609.2 sería enviar r como punto comprimido). emisores = número
    de claves distintas (por defecto, una por firma)."""
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    emisores = emisores or n
    claves = [ec.generate_private_key(ec.SECP256R1()) for _ in range(emisores)]
    pubs = []
    for k in claves:
        nums = k.public_key().public_numbers()
        pubs.append((nums.x, nums.y))
    out = []
    for i in range(n):
        j = i % emisores
        msg = payload + i.to_bytes(4, "big")
        h = hashlib.sha256(msg).digest()
        r, s = utils.decode_dss_signature(claves[j].sign(h, ec.ECDSA(utils.Prehashed(hashes.SHA256()))))
        e = int.from_bytes(h, "big")
        R = _punto_R(e, r, s, pubs[j])
        out.append(Firma(e, r, s, pubs[j], y_bit=R[1] & 1, xR=R[0]))
    return out


def _punto_R(e, r, s, q):
    """El firmante conoce R = k·G; aquí, sin acceso a k, se recupera fuera de la medición."""
    guardado = CNT.m
    w = pow(s, -1, N)
    R = to_affine(add(fixed_base().mul(e * w % N), var_mul(r * w % N, q)))
    CNT.m = guardado
    return R


def _paridad_R(e, r, s, q):
    return _punto_R(e, r, s, q)[1] & 1


def firma_con_x_mayor_que_n(seed=7):
    """Construye una firma ECDSA P-256 válida (para una clave pública Q sin clave privada conocida)
    cuyo R tiene x(R) ≥ n, es decir, r = x(R) − n. Sirve para probar el caso borde que con firmas
    reales solo ocurre con probabilidad ≈ 2⁻¹²⁸.
    Se elige R con x en [n, p), un s y un e cualesquiera, y se despeja Q = u2⁻¹·(R − u1·G)."""
    rng = random.Random(seed)
    guardado = CNT.m
    while True:
        x = N + rng.randrange(P - N)
        rhs = (x * x * x + A * x + B) % P
        y = pow(rhs, (P + 1) // 4, P)
        if y * y % P == rhs:
            break
    R = (x, y)
    r = x - N
    s = rng.randrange(1, N)
    e = rng.randrange(1, N)
    w = pow(s, -1, N)
    u1, u2 = e * w % N, r * w % N
    Q = to_affine(var_mul(pow(u2, -1, N), to_affine(add((R[0], R[1], 1), neg(fixed_base().mul(u1))))))
    CNT.m = guardado
    return Firma(e, r, s, Q, y_bit=y & 1, xR=x)


def alterar(f: Firma, bit=0) -> Firma:
    """Copia de la firma con el hash del mensaje alterado en un bit."""
    return Firma(f.e ^ (1 << bit), f.r, f.s, f.q, f.R, f.y_bit, f.xR)
