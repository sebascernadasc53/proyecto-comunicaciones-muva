"""Pruebas del modelo de verificación por lotes (lotes_ecc.py) con firmas reales de `cryptography`.

    python src/test_lotes.py
"""
import random
import lotes_ecc as L

firmas = L.firmas_reales(32)

# 1. La verificación individual del modelo coincide con cryptography: acepta las válidas...
assert all(L.verificar_individual(f) for f in firmas), "firma válida rechazada"
# ...y rechaza cualquier alteración de un bit del hash del mensaje (muestra de 64 bits por firma)
rng = random.Random(1)
for f in firmas[:8]:
    for b in rng.sample(range(256), 64):
        assert not L.verificar_individual(L.alterar(f, b))
print("Individual: 32 firmas válidas aceptadas, 512 alteraciones de un bit rechazadas")

# 2. El lote válido se acepta (R comprimido y sin comprimir) y cualquier firma alterada lo invalida
for f in firmas:
    f.R = L.decompress(f.r, f.y_bit)
assert L.verificar_lote(firmas) and L.verificar_lote(firmas, descomprimir=False)
for i in range(len(firmas)):
    malo = list(firmas); malo[i] = L.alterar(malo[i], rng.randrange(256))
    assert not L.verificar_lote(malo), f"lote con la firma {i} alterada aceptado"
print("Lote de 32: aceptado; las 32 variantes con una firma alterada, rechazadas")

# 3. Paridad de y equivocada (R = -R real) y s alterado también se rechazan
malo = list(firmas); malo[3] = L.Firma(malo[3].e, malo[3].r, malo[3].s, malo[3].q, y_bit=1 - malo[3].y_bit)
assert not L.verificar_lote(malo)
malo = list(firmas); malo[5] = L.Firma(malo[5].e, malo[5].r, (malo[5].s + 1) % L.N, malo[5].q, y_bit=malo[5].y_bit)
assert not L.verificar_lote(malo)

# 4. Dos firmas inválidas que se compensan (e_1 + d, e_2 - d con el mismo emisor) no pasan gracias a z_i
f1, f2 = L.firmas_reales(2, emisores=1)
d = 12345
# Con z_1 = z_2 = 1 la suma de los dos errores sería δ·w1·G − δ·w2·G ≠ O en general; se fuerza el
# caso peligroso eligiendo los deltas para que se anulen exactamente sin aleatorización.
w1, w2 = pow(f1.s, -1, L.N), pow(f2.s, -1, L.N)
d2 = d * w1 * pow(w2, -1, L.N) % L.N
a = L.Firma((f1.e + d) % L.N, f1.r, f1.s, f1.q, y_bit=f1.y_bit)
b = L.Firma((f2.e - d2) % L.N, f2.r, f2.s, f2.q, y_bit=f2.y_bit)
class SinAzar:                       # z_i = 1 para todos: la suma ingenua aceptaría el par
    def randrange(self, a, b=None): return 1
assert L.verificar_lote([a, b], rng=SinAzar()), "el ataque de compensación debería pasar sin z_i aleatorios"
assert not L.verificar_lote([a, b]), "con z_i aleatorios el par compensado debe rechazarse"
print("Firmas compensadas: aceptadas con z_i = 1 (inseguro), rechazadas con z_i aleatorios de 128 bits")

# 5. Caso borde x(R) = r + n: r = x(R) mod n no basta para descomprimir R; hace falta la x transmitida
f = L.firma_con_x_mayor_que_n()
assert f.xR >= L.N and f.xR - L.N == f.r
# La firma es válida para cryptography (referencia independiente del modelo)...
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, utils
pub = ec.EllipticCurvePublicNumbers(f.q[0], f.q[1], ec.SECP256R1()).public_key()
pub.verify(utils.encode_dss_signature(f.r, f.s), f.e.to_bytes(32, "big"),
           ec.ECDSA(utils.Prehashed(hashes.SHA256())))
# ...y para el modelo individual (comparación r·Z² == X o (r + n)·Z² == X)
assert L.verificar_individual(f)
# En lote, con la x completa de rSig se acepta; suponiendo x(R) = r (comportamiento anterior) se
# rechazaría una firma válida.
lote = firmas[:7] + [f]
assert L.verificar_lote(lote), "lote con x(R) = r + n rechazado"
sin_x = L.Firma(f.e, f.r, f.s, f.q, y_bit=f.y_bit)
assert not L.verificar_lote(firmas[:7] + [sin_x])
assert not L.verificar_lote(firmas[:7] + [L.alterar(f, 9)])
print("x(R) = r + n: firma válida para cryptography y el modelo; el lote la acepta con la x de rSig "
      "y la rechazaría usando solo r")

# 6. Coeficientes z_i: uniformes en [1, 2^128 - 1] (incluye pares; nunca 0 ni >= 2^128)
zs = [L.coeficiente_lote(random.Random(i)) for i in range(2000)]
assert all(1 <= z < 2**128 for z in zs)
pares = sum(z % 2 == 0 for z in zs)
assert 850 < pares < 1150, pares          # ~50 % pares (con | 1 serían 0)
assert (2**128 - 1) < L.N                 # valores distintos mod n => cota 1/(2^128 - 1)
print(f"Coeficientes z_i: 2000 muestras en [1, 2^128), {pares} pares (uniforme, no forzado a impar)")
print("OK")
