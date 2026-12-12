# Resultados de la comprobación equipo propio (12/12/2026)

> **Nota:** esta ejecución es desde el 12/12/2026 la referencia del equipo propio en [`resultados.md`](resultados.md) y en la memoria. Después de ejecutarla se renombraron los ficheros de datos: `docs/datos/comprobacion_bench.json` → `docs/datos/bench.json` y `docs/datos/escalabilidad_comp.json` → `docs/datos/escalabilidad.json` (la ejecución anterior pasó a `docs/datos/escalabilidad_anterior.json`). Las salidas de abajo se copian tal cual, con los nombres originales. El primer `sensibilidad_canal.py` usó los datos de la ejecución anterior (entonces en `escalabilidad.json`); `docs/datos/sensibilidad_canal.json` se regeneró después con los de esta ejecución.

## Test: `test_basic.py`
Comando ejecutado:
```bash
python src/test_basic.py
```

Resultado:
```
--- Curva p256 (secp256r1) ---
Mensaje íntegro (287 B): OK
2296 alteraciones de 1 bit probadas -> 0 aceptadas
Emisor no registrado: rechazado.
--- Curva bp256 (brainpoolP256r1) ---
Mensaje íntegro (287 B): OK
2296 alteraciones de 1 bit probadas -> 0 aceptadas
Emisor no registrado: rechazado.
Mensaje p256 con receptor bp256: rechazado. TODO OK
```

## Test: `test_cert.py`
Comando ejecutado:
```bash
python src/test_cert.py
```
Resultado:
```
Certificado sintético: 131 B (HashedId8 = 4b39e17abb023e3d)
Mensaje con digest: 127 B | con certificado: 252 B (+125 B)
Digest desconocido rechazado; certificado completo aceptado y cacheado; digest aceptado después: OK
  digest      caché=True : 1016 alteraciones de 1 bit -> 0 aceptadas
  digest      caché=False: 1016 alteraciones de 1 bit -> 0 aceptadas
  certificado caché=True : 2016 alteraciones de 1 bit -> 0 aceptadas
  certificado caché=False: 2016 alteraciones de 1 bit -> 0 aceptadas
AA no confiable y PSID no autorizado: rechazados. TODO OK
```
## Test: `test_lotes.py`
Comando ejecutado:
```bash
python src/test_lotes.py
```
Resultado:
```
Individual: 32 firmas válidas aceptadas, 512 alteraciones de un bit rechazadas
Lote de 32: aceptado; las 32 variantes con una firma alterada, rechazadas
Firmas compensadas: aceptadas con z_i = 1 (inseguro), rechazadas con z_i aleatorios de 128 bits
x(R) = r + n: firma válida para cryptography y el modelo; el lote la acepta con la x de rSig y la rechazaría usando solo r
Coeficientes z_i: 2000 muestras en [1, 2^128), 996 pares (uniforme, no forzado a impar)
OK
```
## Test: `bench.py`
Comando ejecutado:
```bash
python src\bench.py 5000 --json=docs\datos\comprobacion_bench.json
```

Resultado: 
```
Python 3.13.15 | cryptography 50.0.2 (OpenSSL 4.0.3 29 Sep 2026) | Windows-11-10.0.26300-SP0 | Intel64 Family 6 Model 186 Stepping 2, GenuineIntel

=== RESULTADOS  (n=5000 repeticiones por operación, tras 200 de calentamiento; carga útil 200 B) ===

  [p256 ] secp256r1  (mensaje firmado: 287 B)
    firmar     mediana=   21.6 µs   p5=   21.3 µs   p95=   23.4 µs   ->    46296 op/s
    verificar  mediana=   53.4 µs   p5=   53.1 µs   p95=   56.7 µs   ->    18727 op/s
    Verificar cuesta 2.5x más que firmar.
    Histograma: .\docs\figuras\hist_p256.png

  [bp256] brainpoolP256r1  (mensaje firmado: 287 B)
    firmar     mediana=  229.8 µs   p5=  225.2 µs   p95=  319.1 µs   ->     4352 op/s
    verificar  mediana=  223.7 µs   p5=  220.9 µs   p95=  255.6 µs   ->     4470 op/s
    Verificar cuesta 1.0x más que firmar.
    Histograma: .\docs\figuras\hist_bp256.png

  Brainpool P256r1 / NIST P-256 (cociente de medianas de tiempo):
    firmar    : 10.64x
    verificar : 4.19x

=== REFERENCIA: openssl speed ecdsap256 ecdsabrp256r1 (1 hilo, ~3 s por prueba) ===
Usando: C:\Strawberry\c\bin\openssl.EXE
OpenSSL 3.6.1 27 Jan 2026 (Library: OpenSSL 3.6.1 27 Jan 2026)

=== COMPARACIÓN Python vs openssl ===
  Cociente = ops/s de Python ÷ ops/s de openssl.
  [p256 ] openssl: firmar=59563 op/s (16.8 µs/op)   verificar=19201 op/s (52.1 µs/op)
          firmar    : 0.78x   sobrecarga ≈ +4.8 µs por firma     (+22 %)
          verificar : 0.98x   sobrecarga ≈ +1.3 µs por verificación (+2 %)
  [bp256] openssl: firmar=4735 op/s (211.2 µs/op)   verificar=4655 op/s (214.8 µs/op)
          firmar    : 0.92x   sobrecarga ≈ +18.6 µs por firma     (+8 %)
          verificar : 0.96x   sobrecarga ≈ +8.9 µs por verificación (+4 %)

Resultados guardados en docs\datos\comprobacion_bench.json

```

## Test: `escalabilidad.py`
Comando ejecutado:
```bash
python src\escalabilidad.py 5000 --json=docs\datos\escalabilidad_comp.json
```
Resultados:
```
Python 3.13.15 | cryptography 50.0.2 (OpenSSL 4.0.3 29 Sep 2026) | Windows-11-10.0.26300-SP0 | 20 núcleos lógicos

=== HIPÓTESIS ===
H1  Intersección densa: todos los vehículos están en alcance radio y se oyen entre sí; cada uno emite
    f mensajes/s (CAM, 1-10 Hz según EN 302 637-2) y el receptor verifica TODOS los mensajes
    (sin verificación bajo demanda ni descarte por relevancia).
H2  Capacidad de CPU = verificaciones/s medidas × rho (fracción de CPU para seguridad). N_max = V / f.
    Se usa la MEDIANA del coste por verificación; la cola (p95) reduciría la cifra un 10-30 %.
H3  Mensajes con digest y certificado del emisor en caché (caso normal); se da también el peor caso
    (certificado completo validado en cada mensaje, sin caché). No se cuenta la firma propia
    (≤ 10/s, despreciable) ni el resto de la pila (GeoNetworking, aplicación).
H4  Paralelo: mensajes independientes repartidos entre procesos/hilos sin coste de reparto. La
    capacidad con K núcleos = capacidad de 1 núcleo × aceleración medida con K procesos (incluye el
    efecto de turbo, SMT y caché compartida de este equipo), acotada a K por prudencia.
H5  Lotes: no implementado en OpenSSL; aceleración teórica S(n) = n·M_ind / M_lote(n) contada en
    multiplicaciones de F_p (lotes_ecc.py), variante ECDSA* con R comprimido (1609.2 permite enviar
    r como punto comprimido; R se descomprime desde la x de rSig, que puede ser r o r + n), z_i
    uniformes en [1, 2^128), emisores distintos en el lote, todas las firmas
    válidas. Se aplica solo a la parte ECDSA del tiempo medido: t(n) = t_resto + t_ecdsa / S(n).
H6  Canal: un canal ITS-G5 de 10 MHz a 6 Mb/s, CBR de referencia 0,6 (ver canal.py).
H7  Ocupación física: radio de alcance R, accesos × sentidos × carriles, un vehículo cada d metros
    (atasco d≈7 m; tráfico denso en movimiento d≈15-20 m).

=== 1. COSTE POR VERIFICACIÓN, 1 núcleo (n=5000, mediana) ===
  P-256, digest                          mediana=   53.2 µs  p5=   52.9  p95=   56.9  ->    18797 ver/s
  P-256: parte no ECDSA (parseo+hash)    mediana=    2.9 µs  p5=    2.8  p95=    3.0  ->   344828 ver/s
  Brainpool P256r1, digest               mediana=  225.9 µs  p5=  222.2  p95=  354.3  ->     4427 ver/s
  P-256, certificado sin caché           mediana=  131.2 µs  p5=  130.3  p95=  140.5  ->     7622 ver/s

=== 2. VERIFICACIÓN EN PARALELO (P-256, 2 s por medida, mediana de 3) ===
    k= 1  procesos=    18439 ver/s   hilos=    18355 ver/s
    k= 2  procesos=    37055 ver/s   hilos=    35306 ver/s
    k= 4  procesos=    74066 ver/s   hilos=    69689 ver/s
    k= 6  procesos=   111357 ver/s   hilos=    64027 ver/s
    k= 8  procesos=   127039 ver/s   hilos=    68742 ver/s
    k=10  procesos=   140546 ver/s   hilos=    69326 ver/s
    k=12  procesos=   149241 ver/s   hilos=    68320 ver/s
    k=14  procesos=   160015 ver/s   hilos=    68487 ver/s
    k=16  procesos=   168294 ver/s   hilos=    69073 ver/s
    k=18  procesos=   161389 ver/s   hilos=    68453 ver/s
    k=20  procesos=   165292 ver/s   hilos=    69322 ver/s
    k= 1  aceleración procesos=1.00x (eficiencia 100 %)   hilos=1.00x
    k= 2  aceleración procesos=2.01x (eficiencia 100 %)   hilos=1.91x
    k= 4  aceleración procesos=4.02x (eficiencia 100 %)   hilos=3.78x
    k= 6  aceleración procesos=6.04x (eficiencia 101 %)   hilos=3.47x
    k= 8  aceleración procesos=6.89x (eficiencia  86 %)   hilos=3.73x
    k=10  aceleración procesos=7.62x (eficiencia  76 %)   hilos=3.76x
    k=12  aceleración procesos=8.09x (eficiencia  67 %)   hilos=3.71x
    k=14  aceleración procesos=8.68x (eficiencia  62 %)   hilos=3.71x
    k=16  aceleración procesos=9.13x (eficiencia  57 %)   hilos=3.75x
    k=18  aceleración procesos=8.75x (eficiencia  49 %)   hilos=3.71x
    k=20  aceleración procesos=8.96x (eficiencia  45 %)   hilos=3.76x

=== 3. VERIFICACIÓN POR LOTES (modelo, P-256, lotes de 1 a 1024) ===
  Verificación individual: 3395 multiplicaciones en F_p (media de 32 firmas)
      n M/firma R comp. S(n) comp. S(n) R compl. S(n) 10/emisor t/firma (µs) ver/s 1 núcleo
      1            6620       0.51          0.54           0.51        101.0           9902
      2            4584       0.74          0.80           0.72         70.8          14120
      4            3760       0.90          0.98           0.91         58.6          17062
      8            2673       1.27          1.43           1.26         42.5          23524
     16            2261       1.50          1.73           1.52         36.4          27475
     32            1907       1.78          2.10           2.12         31.2          32090
     64            1672       2.03          2.46           2.87         27.7          36130
    128            1321       2.57          3.30           3.52         22.5          44510
    256            1202       2.83          3.73           4.52         20.7          48297
    512            1111       3.06          4.14            nan         19.4          51668
   1024             967       3.51          5.02            nan         17.2          58061

  Lote de 64 con firmas inválidas (búsqueda binaria de culpables), coste relativo por firma:
      0.0 % inválidas -> 0.49x el coste individual
      0.1 % inválidas -> 0.60x el coste individual
      0.5 % inválidas -> 0.88x el coste individual
      1.0 % inválidas -> 1.22x el coste individual   (peor que verificar una a una)
      2.0 % inválidas -> 1.75x el coste individual   (peor que verificar una a una)
      5.0 % inválidas -> 2.69x el coste individual   (peor que verificar una a una)
     10.0 % inválidas -> 3.61x el coste individual   (peor que verificar una a una)
     20.0 % inválidas -> 4.45x el coste individual   (peor que verificar una a una)

=== 4. NÚMERO MÁXIMO DE VEHÍCULOS (rho=1) ===
  Capacidad de verificación V (ver/s): P-256, 1 núcleo: 18797, P-256, 20 núcleos (aceleración medida): 168498, P-256, 1 núcleo + lotes de 64 (modelo): 36130, P-256 cert. sin caché, 1 núcleo: 7622, Brainpool P256r1, 1 núcleo: 4427
  escenario                                         1      2      3      4      5      6      7      8      9     10   (f, mensajes/s por vehículo)
  P-256, 1 núcleo                               18796   9398   6265   4699   3759   3132   2685   2349   2088   1879
  P-256, 20 núcleos (aceleración medida)       168497  84248  56165  42124  33699  28082  24071  21062  18721  16849
  P-256, 1 núcleo + lotes de 64 (modelo)        36130  18065  12043   9032   7226   6021   5161   4516   4014   3613
  P-256 cert. sin caché, 1 núcleo                7621   3810   2540   1905   1524   1270   1088    952    846    762
  Brainpool P256r1, 1 núcleo                     4426   2213   1475   1106    885    737    632    553    491    442
  Canal, CBR 0.6 (digest, 288 B)                 1119    560    373    280    224    187    160    140    124    112

  Vehículos presentes en la intersección (H7): atasco (7 m): 1029, denso en movimiento (20 m): 360
  P-256, 1 núcleo                              soporta un atasco de 1029 vehículos hasta f =  18.3 Hz
  P-256, 20 núcleos (aceleración medida)       soporta un atasco de 1029 vehículos hasta f = 163.8 Hz
  P-256, 1 núcleo + lotes de 64 (modelo)       soporta un atasco de 1029 vehículos hasta f =  35.1 Hz
  P-256 cert. sin caché, 1 núcleo              soporta un atasco de 1029 vehículos hasta f =   7.4 Hz
  Brainpool P256r1, 1 núcleo                   soporta un atasco de 1029 vehículos hasta f =   4.3 Hz

  Un canal ITS-G5 entrega como mucho 1119 mensajes/s con CBR 0.6 (1866 con el canal saturado). Ocupación de CPU necesaria para verificarlos:
    P-256, 1 núcleo                                6.0 %  (  9.9 % saturado)
    P-256, 20 núcleos (aceleración medida)         0.7 %  (  1.1 % saturado)
    P-256, 1 núcleo + lotes de 64 (modelo)         3.1 %  (  5.2 % saturado)
    P-256 cert. sin caché, 1 núcleo               14.7 %  ( 24.5 % saturado)
    Brainpool P256r1, 1 núcleo                    25.3 %  ( 42.1 % saturado)

  Latencia: con 1119 mensajes/s (canal con CBR 0.6) un lote de n tarda n/λ en llenarse. Mayor lote (potencia de 2) que cabe en 100 ms: n = 64 (57 ms de espera + 1.8 ms de cálculo), ganancia 1.92x.

Resultados guardados en docs\datos\escalabilidad_comp.json
Figura: .\docs\figuras\escalabilidad_nmax.png
Figura: .\docs\figuras\escalabilidad_paralelo.png
Figura: .\docs\figuras\escalabilidad_lotes.png
```
## Test: `sensibilidad_canal.py`
Comando ejecutado:
```bash
python src\sensibilidad_canal.py --json=docs\datos\sensibilidad_canal.json
```
Resultados:
```
Datos: docs\datos\escalabilidad.json  |  V (ver/s, 1 núcleo): P-256 13316, Brainpool 3151

| Carga útil (B) | Mensaje (B) | CBR | Mensajes/s del canal | N canal a 10 Hz | CPU P-256 | CPU Brainpool | Holgura P-256 | Holgura Brainpool |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 188 | 0.4 | 980 | 98 | 7.4 % | 31.1 % | 13.6x | 3.2x |
| 100 | 188 | 0.6 | 1471 | 147 | 11.0 % | 46.7 % | 9.1x | 2.1x |
| 100 | 188 | 1.0 | 2451 | 245 | 18.4 % | 77.8 % | 5.4x | 1.3x |
| 200 | 288 | 0.4 | 746 | 75 | 5.6 % | 23.7 % | 17.8x | 4.2x |
| 200 **(base)** | 288 | 0.6 | 1119 | 112 | 8.4 % | 35.5 % | 11.9x | 2.8x |
| 200 | 288 | 1.0 | 1866 | 187 | 14.0 % | 59.2 % | 7.1x | 1.7x |
| 300 | 388 | 0.4 | 595 | 60 | 4.5 % | 18.9 % | 22.4x | 5.3x |
| 300 | 388 | 0.6 | 893 | 89 | 6.7 % | 28.3 % | 14.9x | 3.5x |
| 300 | 388 | 1.0 | 1488 | 149 | 11.2 % | 47.2 % | 8.9x | 2.1x |

Peor caso para la CPU (100 B, CBR 1.0): 2451 mensajes/s, 245 vehículos a 10 Hz; P-256 ocupa el 18 % de un núcleo y Brainpool el 78 %.
Conclusión: en todas las combinaciones un núcleo basta, el límite sigue siendo el canal.
Guardado en docs\datos\sensibilidad_canal.json
```
Comando ejecutado:
```bash
python src\sensibilidad_canal.py --datos=docs\datos\escalabilidad_comp.json
```
Resultados: 

```
Datos: docs\datos\escalabilidad_comp.json  |  V (ver/s, 1 núcleo): P-256 18797, Brainpool 4427

| Carga útil (B) | Mensaje (B) | CBR | Mensajes/s del canal | N canal a 10 Hz | CPU P-256 | CPU Brainpool | Holgura P-256 | Holgura Brainpool |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 188 | 0.4 | 980 | 98 | 5.2 % | 22.1 % | 19.2x | 4.5x |
| 100 | 188 | 0.6 | 1471 | 147 | 7.8 % | 33.2 % | 12.8x | 3.0x |
| 100 | 188 | 1.0 | 2451 | 245 | 13.0 % | 55.4 % | 7.7x | 1.8x |
| 200 | 288 | 0.4 | 746 | 75 | 4.0 % | 16.9 % | 25.2x | 5.9x |
| 200 **(base)** | 288 | 0.6 | 1119 | 112 | 6.0 % | 25.3 % | 16.8x | 4.0x |
| 200 | 288 | 1.0 | 1866 | 187 | 9.9 % | 42.1 % | 10.1x | 2.4x |
| 300 | 388 | 0.4 | 595 | 60 | 3.2 % | 13.4 % | 31.6x | 7.4x |
| 300 | 388 | 0.6 | 893 | 89 | 4.8 % | 20.2 % | 21.1x | 5.0x |
| 300 | 388 | 1.0 | 1488 | 149 | 7.9 % | 33.6 % | 12.6x | 3.0x |

Peor caso para la CPU (100 B, CBR 1.0): 2451 mensajes/s, 245 vehículos a 10 Hz; P-256 ocupa el 13 % de un núcleo y Brainpool el 55 %.
Conclusión: en todas las combinaciones un núcleo basta, el límite sigue siendo el canal.
```
## Test: `bench_cert.py`
Comando ejecutado:
```bash
python src/bench_cert.py 5000
```
Resultados 
```
Python 3.13.15 | cryptography 50.0.2 | Intel64 Family 6 Model 186 Stepping 2, GenuineIntel | n=5000 (+200 calentamiento) | payload=200 B

=== COSTE POR OPERACIÓN (µs) ===
  operación                             mediana       p5      p95     op/s
  firmar (digest)                          21.3     21.1     23.3    46948
  firmar (certificado)                     22.0     21.2     26.0    45455
  verificar digest (cert en caché)         53.7     53.2     79.9    18622
  verificar cert, caché acierta            54.4     54.1     63.3    18382
  verificar cert, sin caché               130.5    129.8    144.1     7663
  verificar cert, 1er contacto            131.2    130.5    145.2     7622
    · HashedId8 del cert (SHA-256)          0.6      0.5      0.6  1666667
    · validar cert (firma AA+punto)        72.4     72.0     83.4    13812

=== TAMAÑO Y TIEMPO EN EL AIRE (802.11p, 10 MHz, 6 Mb/s, +80 B de cabeceras inferiores) ===
  digest       mensaje seguro= 288 B  trama= 368 B  aire=   536 µs
  certificado  mensaje seguro= 413 B  trama= 493 B  aire=   704 µs
  El certificado añade 125 B (+43 % de mensaje, +31 % de tiempo en el aire)

=== ESCALABILIDAD (CBR = N·f·t_aire; CPU = 1 núcleo dedicado solo a verificar) ===
  política                     f  CBR/veh N canal@0.6 N canal@1   N CPU  limita
  siempre digest               1   0.054%        1119      1866   18622  canal
  siempre cert (caché)         1   0.070%         852      1420   18382  canal
  siempre cert (sin caché)     1   0.070%         852      1420    7663  canal
  ETSI 1 cert/s (caché)        1   0.070%         852      1420   18382  canal
  siempre digest              10   0.536%         112       187    1862  canal
  siempre cert (caché)        10   0.704%          85       142    1838  canal
  siempre cert (sin caché)    10   0.704%          85       142     766  canal
  ETSI 1 cert/s (caché)       10   0.553%         109       181    1860  canal
```

## Notebook
Ver [`notebooks/demo_pruebas.ipynb`](notebooks/demo_pruebas.ipynb)