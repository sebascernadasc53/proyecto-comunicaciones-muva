# Resultados

> **Trazabilidad:** la tabla de [Origen de cada cifra](#origen-de-cada-cifra), al final, indica para cada tabla el comando, la máquina, la fecha y el fichero de datos que la generó. Las afirmaciones normativas, con cláusula y página, están en [`referencias_normativas.md`](referencias_normativas.md).

> **Nota:** todos los resultados de este documento se obtuvieron ejecutando los scripts de `src/` desde la terminal, como se indica en el README. **No se tomó ningún resultado del notebook** `notebooks/demo_pruebas.ipynb`, que solo sirve para una demostración rápida (con menos repeticiones) y no guarda figuras ni datos en `docs/`.

## Test 1: Firma y verificación
Ejecución de `src\test_basic.py`
Funciona como es de esperar, Emisores desconocidos y alteraciones de un bit no se verifican.
Desde el Test 3 la prueba se repite para NIST P-256 y Brainpool P256r1 con un mensaje de 287 B
(2296 alteraciones de un bit por curva, 0 aceptadas) y comprueba que un mensaje firmado con una curva
no verifica con un receptor de la otra.

## Test 2: medir firma/verificación con miles de repeticiones
Ejecución de `src\bench.py`
Firma: ~46300 op/s
Verificación: ~18700 op/s

### Comparación con openssl:
``` bash
=== COMPARACIÓN Python vs openssl ===
  Cociente = ops/s de Python ÷ ops/s de openssl.
  [p256 ] openssl: firmar=59563 op/s (16.8 µs/op)   verificar=19201 op/s (52.1 µs/op)
          firmar    : 0.78x   sobrecarga ≈ +4.8 µs por firma     (+22 %)
          verificar : 0.98x   sobrecarga ≈ +1.3 µs por verificación (+2 %)

```

## Test 3: NIST P-256 frente a Brainpool P256r1
Ejecución de `src\bench.py 5000` (por defecto mide las dos curvas; `--curve=p256` o `--curve=bp256` para una sola).

### Hipótesis de la medición
- Carga útil sintética de **200 B** (`CAM_PAYLOAD_LEN` en `src/v2x_common.py`), del orden de un CAM con
  contenedor de baja frecuencia. Mensaje firmado total: 200 + 15 (cabecera) + 8 (HashedId8) + 64 (r, s) = **287 B**.
  El tamaño apenas influye: SHA-256 sobre 287 B cuesta < 1 µs frente a decenas de µs de ECDSA.
- Firma con digest del firmante (HashedId8), no con el certificado completo.
- Hash de firma según IEEE 1609.2: `H(H(tbs) || H(firmante))`, SHA-256 en ambas curvas.
- 5000 repeticiones por operación tras 200 de calentamiento; se reporta mediana, p5 y p95. Un solo hilo.
- Referencia independiente: `openssl speed -seconds 3 ecdsap256 ecdsabrp256r1`.

### Resultados en el equipo propio
Entorno: `openssl` de línea de comandos 3.6.1; `cryptography` 50.0.2 (trae su propio OpenSSL 4.0.3). Ejecución del 12/12/2026, datos en `docs/datos/bench.json`.

| Curva | Operación | Mediana (µs) | p5 (µs) | p95 (µs) | op/s (mediana) | openssl speed (op/s) | Python ÷ openssl |
|---|---|---:|---:|---:|---:|---:|---:|
| NIST P-256 | firmar | 21.6 | 21.3 | 23.4 | 46 296 | 59 563 | 0.78x |
| NIST P-256 | verificar | 53.4 | 53.1 | 56.7 | 18 727 | 19 201 | 0.98x |
| Brainpool P256r1 | firmar | 229.8 | 225.2 | 319.1 | 4 352 | 4 735 | 0.92x |
| Brainpool P256r1 | verificar | 223.7 | 220.9 | 255.6 | 4 470 | 4 655 | 0.96x |

Cociente Brainpool / P-256 (medianas): firmar 10.64x, verificar 4.19x.

Los histogramas de esta ejecución (firma arriba, verificación abajo) están en `docs/figuras/hist_p256.png`
y `docs/figuras/hist_bp256.png`; `bench.py` los regenera en cada ejecución.

**Ejecuciones anteriores en el mismo equipo.** Hasta el 12/12/2026 la referencia era una ejecución un ~40 % más lenta
(P-256 firmar 30.0 µs y verificar 74.9 µs; Brainpool 328.6 y 314.2 µs; p95 de P-256 al verificar 85.8 µs).
`openssl speed` bajó en la misma proporción en aquella ejecución (13 588 frente a 19 201 verificaciones/s de P-256),
así que la diferencia se debe al estado del equipo y no a la medición. No basta con tener otras aplicaciones abiertas: el 12/12/2026, con el navegador y la aplicación de Claude abiertos, `bench.py 2000 --curve=p256` dio 53,1 µs al verificar (19 241 op/s en `openssl speed`), igual que sin ellos. **La causa es el modo de energía de Windows:** aquella ejecución se hizo en «Ahorro de energía» y la del 12/12/2026 en «Equilibrado». Comprobado ese mismo día: con «Ahorro de energía», `bench.py 2000 --curve=p256` dio 30,1 µs al firmar y **75,1 µs al verificar** (p95 138,7 µs), las mismas medianas que la ejecución anterior, frente a 21,6 y 53,1 µs en «Equilibrado». En ese modo `openssl speed` también se vuelve inestable: dio 41 337 firmas/s pero solo 6 351 verificaciones/s (cociente Python/OpenSSL de 2,10x al verificar), probablemente porque Windows lo pasa a un núcleo de eficiencia o reduce su frecuencia durante la prueba. Por eso los benchmarks deben ejecutarse en «Equilibrado» o «Máximo rendimiento».
Los cocientes no cambiaron: 10.95x al firmar y 4.19x al verificar, con Python entre 0.78x y 0.98x
de `openssl speed`. Una ejecución todavía anterior fue más lenta y dispersa (P-256 verificar 108.9 µs, Brainpool
387.4 µs, p95 de Brainpool hasta 852 µs; cocientes 9.7x y 3.6x). Se toma como referencia la ejecución más limpia,
la del 12/12/2026, que tiene la menor dispersión de las tres.

### Contraste: contenedor en la nube (x86_64, 4 vCPU, Linux)
Python 3.13.18, cryptography 50.0.1 (OpenSSL 4.0.2); `openssl` de línea de comandos 3.0.13.

| Curva | Operación | Mediana (µs) | p5 (µs) | p95 (µs) | openssl speed (op/s) | Python ÷ openssl |
|---|---|---:|---:|---:|---:|---:|
| NIST P-256 | firmar | 26.6 | 26.1 | 35.5 | 43 342 | 0.87x |
| NIST P-256 | verificar | 75.1 | 73.7 | 96.4 | 13 364 | 1.00x |
| Brainpool P256r1 | firmar | 282.0 | 253.9 | 378.6 | 2 981 | 1.19x |
| Brainpool P256r1 | verificar | 300.0 | 280.0 | 531.4 | 3 242 | 1.03x |

Cociente Brainpool / P-256: firmar 10.61x, verificar 3.99x. El cociente entre curvas se mantiene en
las dos máquinas (~10-11x firmando, ~4x verificando), aunque las cifras absolutas cambien.

### Lectura
- **Brainpool es ~4x más lenta verificando y ~11x más lenta firmando** que P-256. Para un receptor
  V2X lo relevante es la verificación: en el equipo propio un núcleo pasa de ~18 700 (P-256) a ~4 500
  (Brainpool) verificaciones/s.
- El motivo no es la seguridad (ambas ofrecen ~128 bits) sino la implementación: OpenSSL tiene para P-256
  código optimizado específico (`ecp_nistz256`, con ensamblador y tablas precalculadas para la firma),
  mientras que Brainpool usa la aritmética genérica de curvas en campos primos. Por eso la firma, que
  aprovecha las tablas precalculadas del punto base, gana mucho más en P-256 que la verificación.
- **Qué compara exactamente el contraste con OpenSSL.** `cryptography` usa OpenSSL como motor criptográfico, así que no es una implementación totalmente independiente: lo que se contrasta es la *medición* (el bucle de Python, el temporizador y la mediana) frente a la herramienta de medida de OpenSSL. Además las operaciones no son idénticas: `openssl speed` firma y verifica un resumen fijo, mientras que el script construye el mensaje, calcula dos SHA-256 y codifica r y s en cada llamada. Por eso sirve para descartar errores de orden de magnitud y estimar la sobrecarga de Python, no como validación independiente de la implementación ECDSA.
- Python y `openssl speed` quedan entre 0.78x y 0.98x en el equipo propio (±20 % en la nube), lejos del
  orden de magnitud que obligaría a revisar la medición. La mayor diferencia es la firma P-256 (+4.8 µs,
  22 %): es la sobrecarga fija por llamada (construir el mensaje, dos SHA-256, codificar r/s), que pesa
  más cuanto más rápida es la operación; en verificación la sobrecarga es de solo 1-9 µs (2-4 %).
- La dispersión es mayor en Brainpool (p95/p5 = 1.42 al firmar y 1.16 al verificar, frente a 1.10 y
  1.07 en P-256). Los histogramas muestran un pico estrecho junto al mínimo y una cola larga a la
  derecha (en la firma Brainpool llega a ~480 µs), compatible con interrupciones del sistema y cambios
  de frecuencia de la CPU, que afectan más a las operaciones largas; por eso se usa la mediana.
## Test 4: certificado completo frente a digest
Código: `src/certificados.py` (certificado sintético y modos de `SignerIdentifier`), `src/test_cert.py` (pruebas) y `src/bench_cert.py` (benchmark). Ejecución:

``` bash
python src/test_cert.py
python src/bench_cert.py 5000            # opcional: --payload=200
```

### Qué se ha implementado
- **Certificado sintético de 131 B**, con los campos de un certificado de autorización (AT) explícito de IEEE 1609.2 / ETSI TS 103 097: versión, tipo, `issuer` (HashedId8 de la AA), `id`, `cracaId`, `crlSeries`, validez (`Time32` + duración en horas), `appPermissions` (PSID de CAM y DENM), clave de verificación P-256 comprimida y firma ECDSA de la autoridad de autorización (AA). No es COER real, pero el tamaño es del orden de un AT real (~130-150 B).
- **Mensaje con `SignerIdentifier`** como CHOICE: `0x80` + HashedId8 (9 B) o `0x81` + `01 01` + certificado (134 B). El certificado completo añade **125 B** a cada mensaje.
- **Receptor** con la AA como ancla de confianza y caché de certificados validados (clave: HashedId8, comprobando además que los bytes del certificado coinciden). Comprueba emisor, firma de la AA, validez temporal y que el PSID del mensaje esté autorizado. Un mensaje con digest de un certificado que no está en caché se rechaza (ahí iría P2PCD).
- **Pruebas** (`test_cert.py`): alterar cualquier bit de un mensaje (digest o certificado, con y sin caché) lo invalida (0 de 6064 alteraciones aceptadas en las cuatro combinaciones); un certificado alterado no entra en la caché; una AA no confiable y un PSID no autorizado se rechazan; tras recibir el certificado una vez, los mensajes con digest verifican.

### Resultados en el equipo propio (1 hilo, n = 5000, payload = 200 B)
Entorno: el mismo del Test 3 (`cryptography` 50.0.2). Ejecución del 12/12/2026; salida en [`resultados_pc.md`](resultados_pc.md).

| Operación | Mediana (µs) | p5 (µs) | p95 (µs) | op/s |
|---|---:|---:|---:|---:|
| Firmar (digest) | 21,3 | 21,1 | 23,3 | 46 948 |
| Firmar (certificado) | 22,0 | 21,2 | 26,0 | 45 455 |
| Verificar con digest (certificado en caché) | 53,7 | 53,2 | 79,9 | 18 622 |
| Verificar con certificado, caché acierta | 54,4 | 54,1 | 63,3 | 18 382 |
| Verificar con certificado, sin caché | 130,5 | 129,8 | 144,1 | 7 663 |
| Verificar con certificado, primer contacto | 131,2 | 130,5 | 145,2 | 7 622 |
| · HashedId8 del certificado (SHA-256) | 0,6 | 0,5 | 0,6 | |
| · Validar certificado (firma de la AA + descompresión del punto) | 72,4 | 72,0 | 83,4 | |

Firmar con certificado hace el mismo trabajo criptográfico que firmar con digest (solo cambia qué bytes se concatenan), y en efecto cuestan lo mismo (21,3 y 22,0 µs). Por la misma razón, digest y "certificado con acierto de caché" son indistinguibles (53,7 frente a 54,4 µs): el parseo y el SHA-256 del certificado cuestan <1 µs. Lo que encarece el certificado completo es **validarlo** (una segunda verificación ECDSA, ~2,4x el coste por mensaje), y eso solo ocurre en el primer contacto con cada emisor o si no hay caché.

La ejecución anterior en el mismo equipo fue un ~40 % más lenta (verificar con digest 85,8 µs, sin caché 188,6 µs, cociente 2,2x) y mostraba una diferencia de firma digest/certificado (30,7 frente a 48,3 µs) que era ruido: en esta ejecución desaparece.

### Contraste: contenedor en la nube (Python 3.13.18, cryptography 50.0.1, Intel Xeon 2.3 GHz)
`openssl speed ecdsap256` en la misma máquina: 19,3 µs firmar y 60,6 µs verificar, coherente con la cifra de Python.

| Operación | Mediana (µs) | p95 (µs) | op/s |
|---|---:|---:|---:|
| Firmar (digest o certificado: igual coste) | 22,2 | 27,7 | ~45 000 |
| Verificar con digest (certificado en caché) | 63,1 | 79,1 | ~15 800 |
| Verificar con certificado, caché acierta | 63,9 | 95,5 | ~15 700 |
| Verificar con certificado, sin caché | 155,2 | 206,3 | ~6 400 |
| Verificar con certificado, primer contacto | 156,6 | 226,3 | ~6 400 |
| · HashedId8 del certificado (SHA-256) | 0,4 | 0,4 | |
| · Validar certificado (firma de la AA + descompresión del punto) | 81,8 | 101,1 | |

Las cifras absolutas son ~15 % peores que en el equipo propio (en la ejecución anterior del equipo propio eran ~25-30 % mejores), pero las proporciones se mantienen: sin caché la verificación cuesta ~2,2-2,5x y el parseo del certificado es despreciable.

### Tamaño y tiempo en el aire (no depende de la máquina)

| Modo | Mensaje seguro | Trama 802.11p | Tiempo en el aire a 6 Mb/s |
|---|---:|---:|---:|
| Digest | 288 B | 368 B | 536 µs |
| Certificado completo | 413 B | 493 B | 704 µs |

El certificado completo supone **+43 % de tamaño del mensaje seguro y +31 % de tiempo en el aire**.

### Carga de canal y número máximo de vehículos
CBR por vehículo = f · t_aire. N canal = vehículos que caben antes de alcanzar el CBR indicado; N CPU = vehículos cuyos mensajes puede verificar un núcleo dedicado (con las medianas de cada máquina).

| Política | f (Hz) | CBR por vehículo | N canal (CBR 0,6) | N canal (CBR 1) | N CPU (equipo propio) | N CPU (nube) |
|---|---:|---:|---:|---:|---:|---:|
| Siempre digest | 1 | 0,054 % | 1119 | 1866 | 18 622 | 15 841 |
| Siempre certificado (con caché) | 1 | 0,070 % | 852 | 1420 | 18 382 | 15 657 |
| Siempre certificado (sin caché) | 1 | 0,070 % | 852 | 1420 | 7 663 | 6 445 |
| Siempre digest | 10 | 0,536 % | 112 | 187 | 1 862 | 1 584 |
| Siempre certificado (con caché) | 10 | 0,704 % | 85 | 142 | 1 838 | 1 566 |
| Siempre certificado (sin caché) | 10 | 0,704 % | 85 | 142 | 766 | 645 |
| ETSI: 1 certificado/s, resto digest (con caché) | 10 | 0,553 % | 109 | 181 | 1 860 | 1 582 |

Conclusiones:
- Con estas hipótesis **el límite es el canal, no la CPU**, en las dos máquinas: a 10 Hz caben ~85-112 vehículos por canal con CBR 0,6, mientras que un núcleo del equipo propio podría verificar los mensajes de ~1 860 (o ~770 si validase el certificado en cada mensaje).
- Enviar siempre el certificado reduce la capacidad del canal un **24 %** (112 → 85 vehículos a 10 Hz). La política de ETSI (certificado una vez por segundo) recupera casi todo: 109 vehículos, solo un 3 % menos que digest puro. A 1 Hz la política ETSI equivale a enviar siempre el certificado.
- La caché de certificados es imprescindible si se envía el certificado completo: sin ella el coste de verificación se multiplica por ~2,2-2,5.

### Hipótesis del modelo
- Certificado y mensaje con formato propio inspirado en 1609.2 / TS 103 097, no COER. La firma va como r||s (64 B); en 1609.2 `EcdsaP256Signature` ocupa 66 B con los tags del CHOICE.
- Cadena de confianza de un solo nivel: la AA es el ancla de confianza del receptor (en realidad AA → RCA, y la cadena de la AA se valida una vez y se cachea). No se comprueban CRL ni revocación.
- `Time32` calculado como segundos Unix − 1072915200 (2004-01-01), sin segundos intercalares.
- Carga útil del CAM: 200 B. Cabeceras no modeladas en el mensaje seguro: 80 B (MAC 802.11 24 + LLC/SNAP 8 + FCS 4 + GeoNetworking básica 4 + común 8 + SHB 28 + BTP-B 4).
- Capa física ITS-G5 (802.11p) en canal de 10 MHz a 6 Mb/s: 40 µs de preámbulo + SIGNAL y símbolos de 8 µs con 48 bits de datos. Un único canal, sin retransmisiones; el CBR cuenta solo el tiempo en el aire (AIFS y backoff no ocupan el canal pero reducen el máximo práctico, por eso se usa CBR 0,6 como referencia, en torno a donde DCC pasa a estado restrictivo).
- Todos los vehículos se oyen entre sí (intersección densa, sin terminales ocultos) y todos los mensajes recibidos se verifican.
- CPU: un núcleo dedicado solo a verificar, sin verificación por lotes ni aceleración hardware. El coste por mensaje de la política ETSI es la media ponderada de los casos con acierto de caché; el primer contacto con cada vehículo se trata como transitorio.

## Test 5: modelo de escalabilidad y verificación por lotes
Código: `src/escalabilidad.py` (mediciones, modelo y figuras), `src/lotes_ecc.py` (modelo de verificación por lotes con recuento de operaciones), `src/test_lotes.py` (pruebas) y `src/canal.py` (hipótesis de capa física, compartidas con `bench_cert.py`). Ejecución:

``` bash
python src/test_lotes.py
python src/escalabilidad.py 5000 --json=docs/datos/escalabilidad.json   # ~1 min; --quick para una prueba rápida
```

Genera `docs/figuras/escalabilidad_nmax.png`, `escalabilidad_paralelo.png` y `escalabilidad_lotes.png`. Las cifras principales son del **equipo propio** (portátil con Intel Core i7-13700H: 6 núcleos de rendimiento con Hyper-Threading + 8 de eficiencia = 20 hilos; Windows 11, Python 3.13.15, cryptography 50.0.2 con OpenSSL 4.0.3; ejecución del 12/12/2026), con los datos completos en `docs/datos/escalabilidad.json`. La ejecución anterior del equipo propio (02/12/2026), un ~40 % más lenta y que se usó hasta el 12/12/2026, se conserva en `docs/datos/escalabilidad_anterior.json`. Como contraste se dan las del contenedor en la nube (4 vCPU Xeon 2,1 GHz, Python 3.13.18, cryptography 50.0.2 con OpenSSL 4.0.3, `openssl speed ecdsap256` = 14 464 verificaciones/s), con los datos completos en `docs/datos/escalabilidad_nube.json`.

`test_lotes.py` en el equipo propio: 32 firmas válidas aceptadas y 512 alteraciones de un bit rechazadas; lote de 32 aceptado y sus 32 variantes con una firma alterada rechazadas; firmas compensadas aceptadas con z_i = 1 y rechazadas con z_i aleatorios. OK.

### Hipótesis del modelo
- **H1** Intersección densa: todos los vehículos se oyen entre sí, cada uno emite f = 1-10 CAM/s (EN 302 637-2) y el receptor verifica **todos** los mensajes (sin verificación bajo demanda).
- **H2** Capacidad V = verificaciones/s medidas (mediana) × ρ, con ρ = 1 (núcleos dedicados a verificar). **N_max = V / f**. Con el p95 en lugar de la mediana, V bajaría un 10-30 %.
- **H3** Caso normal: digest y certificado en caché. Peor caso: certificado completo validado en cada mensaje. No se cuentan la firma propia ni el resto de la pila.
- **H4** Paralelo: mensajes independientes repartidos sin coste de reparto; V(K) = V(1) × aceleración medida con K procesos (acotada a K).
- **H5** Lotes: modelo, no medida (ver abajo). Variante ECDSA\* con R comprimido, z_i de 128 bits, emisores distintos, solo se acelera la parte ECDSA del tiempo (Amdahl).
- **H6** Canal: un canal ITS-G5 de 10 MHz a 6 Mb/s, CBR de referencia 0,6, mensaje con digest de 288 B (Test 4).
- **H7** Ocupación física: 4 accesos × 2 sentidos × 3 carriles en un radio de 300 m; atasco con un vehículo cada 7 m (**1 029 vehículos**) o tráfico denso en movimiento cada 20 m (360).

### 1. Coste por verificación (1 núcleo, n = 5000)

| Caso | Mediana (µs) | p5 | p95 | Verificaciones/s | Nube: mediana (µs) |
|---|---:|---:|---:|---:|---:|
| P-256, digest | 53,2 | 52,9 | 56,9 | 18 797 | 78,8 |
| · parte que no es ECDSA (parseo + 2 SHA-256) | 2,9 | 2,8 | 3,0 | | 2,5 |
| Brainpool P256r1, digest | 225,9 | 222,2 | 354,3 | 4 427 | 291,2 |
| P-256, certificado sin caché | 131,2 | 130,3 | 140,5 | 7 622 | 192,2 |

- Las cifras coinciden con el Test 3 en el mismo equipo (P-256 53,4 µs, Brainpool 223,7 µs) y con `openssl speed` (19 201 verificaciones/s de P-256).
- Cocientes: Brainpool / P-256 = 4,25x y certificado sin caché / digest = 2,47x (3,70x y 2,44x en la nube).
- La parte que no es ECDSA es el 5 % del coste (3 % en la nube): es lo único que los lotes no pueden acelerar.
- Ejecuciones anteriores en el mismo equipo: la del 02/12/2026 (`escalabilidad_anterior.json`) dio P-256 75,1 µs, Brainpool 317,4 µs y sin caché 183,5 µs, un ~40 % más lentas pero con los mismos cocientes (4,23x y 2,44x); otra anterior dio una mediana de P-256 de 102,8 µs con p5 de 74,7 µs (distribución bimodal). Se atribuyen al estado del equipo (ahorro de energía, carga de fondo, cambios de frecuencia), porque `openssl speed` baja en la misma proporción. Se toma como referencia la ejecución del 12/12/2026, la más limpia (p95 solo un 7 % por encima de la mediana en P-256).

### 2. Verificación en paralelo (P-256, 2 s por punto, mediana de 3)

| Procesos / hilos | Procesos (ver/s) | Aceleración | Hilos (ver/s) | Aceleración |
|---:|---:|---:|---:|---:|
| 1 | 18 439 | 1,00x | 18 355 | 1,00x |
| 2 | 37 055 | 2,01x | 35 306 | 1,91x |
| 4 | 74 066 | 4,02x | 69 689 | 3,78x |
| 6 | 111 357 | **6,04x** | 64 027 | 3,47x |
| 8 | 127 039 | 6,89x | 68 742 | 3,73x |
| 10 | 140 546 | 7,62x | 69 326 | 3,76x |
| 12 | 149 241 | 8,09x | 68 320 | 3,71x |
| 14 | 160 015 | 8,68x | 68 487 | 3,71x |
| 16 | 168 294 | **9,13x** | 69 073 | 3,75x |
| 18 | 161 389 | 8,75x | 68 453 | 3,71x |
| 20 | 165 292 | 8,96x | 69 322 | 3,76x |

Contraste en la nube (4 vCPU): 4,13x con 4 procesos y 2,76x con 4 hilos.

- Con procesos la escala es **lineal hasta 6** (6,04x, uno por núcleo de rendimiento) y a partir de ahí crece más despacio: máximo de **~168 000 ver/s (9,1x) con 16 procesos** y 8,96x con 20, aunque el equipo tenga 20 hilos. Es coherente con la arquitectura del i7-13700H ([ficha de Intel](https://www.intel.com/content/www/us/en/products/sku/232128/intel-core-i713700h-processor-24m-cache-up-to-5-00-ghz/specifications.html)), aunque no se ha aislado cada efecto:
  - Solo hay **6 núcleos de rendimiento físicos** (P-cores, hasta 5,0 GHz). Los 20 "núcleos lógicos" son 12 hilos de esos 6 P-cores más 8 núcleos de eficiencia (E-cores, hasta 3,7 GHz y con menos rendimiento por ciclo).
  - Los dos hilos Hyper-Threading de un P-core comparten sus unidades de ejecución: en una operación de cálculo intensivo como ECDSA, el segundo hilo aporta poco.
  - Es un procesador de portátil (45 W de potencia base, 115 W de turbo máximo): con todos los núcleos ocupados la frecuencia de cada uno baja por los límites de potencia y temperatura.
  - El resto del sistema (Windows, otras aplicaciones) sigue usando CPU. El pequeño descenso con 18 y 20 procesos se debe a estas mismas causas y al reparto de procesos que hace el planificador entre P-cores y E-cores.
  - Por orden de magnitud, 9,1x encaja con 6 P-cores a pleno rendimiento más 8 E-cores que aportan cada uno ~0,4 de un P-core; no se ha medido por separado.
- **Ejecución anterior (02/12/2026).** Saturaba en 4,48x con 20 procesos (3,01x con 4) y con hilos en ~2,7x. Como esa misma ejecución fue un ~40 % más lenta en un núcleo, la causa es el modo «Ahorro de energía» de Windows (comprobado, ver Test 3), que limita la potencia y penaliza sobre todo cuando se ocupan muchos núcleos a la vez. Tener el navegador y la aplicación de Claude abiertos no influye: con ellos abiertos un núcleo da la misma cifra que sin ellos (53,1 µs). La conclusión cualitativa (los procesos escalan mejor que los hilos y bastante menos que el número de hilos lógicos) se mantiene, pero la cifra de saturación depende mucho del estado del equipo.
- Con **hilos** escala igual que con procesos hasta 4 (`cryptography` libera el GIL durante la operación de OpenSSL), pero a partir de ahí se estanca en ~69 000 ver/s (3,7x): el parseo y el hash en Python retienen el GIL. Para paralelizar la verificación en Python hay que usar procesos.
- En el modelo, el escenario "20 núcleos" usa la aceleración medida con 20 procesos (8,96x), no 20x.

### 3. Verificación por lotes
`cryptography` (y la API de OpenSSL) **no implementan verificación por lotes de ECDSA**, así que se ha modelado. `src/lotes_ecc.py` implementa en Python puro sobre P-256, contando las multiplicaciones en F_p:
- **Verificación individual** imitando a OpenSSL (`ecp_nistz256`): u1·G con tabla precalculada (ventanas de 7 bits) y u2·Q con ventana con signo de 5 bits. Cuesta ≈ 3 390 multiplicaciones.
- **Verificación por lotes** con el test de exponentes pequeños de Bellare-Garay-Rabin sobre la ecuación de ECDSA\* (Antipa et al.): (Σ z_i·e_i·w_i)·G + Σ (z_i·r_i·w_i)·Q_i − Σ z_i·R_i = O, con z_1 = 1, z_i uniformes en {1, …, 2¹²⁸ − 1} y la suma multiescalar con el método de Pippenger. ECDSA estándar solo transmite r = x(R) mod n; para conocer R hay que enviar el punto. IEEE 1609.2 lo permite: la firma `EcdsaP256Signature` lleva `rSig` como `EccP256CurvePoint`, que puede ser `x-only` (el entero r) o el punto R `compressed-y-0/1` o sin comprimir, a elección del emisor «to allow for fast verification» (ver [`referencias_normativas.md`](referencias_normativas.md), filas 4 y 5).
- **Cota de aceptación falsa.** P-256 tiene orden primo n y cofactor 1, y el receptor comprueba que cada R_i está en la curva. Si una firma i ≥ 2 es falsa, deja en la ecuación un error D_i ≠ O de orden n; fijados los demás coeficientes, solo un valor de z_i mod n anula la suma, y como 2¹²⁸ < n los 2¹²⁸ − 1 valores posibles son distintos mod n. Por tanto un lote con alguna firma falsa se acepta con probabilidad ≤ 1/(2¹²⁸ − 1) ≈ 2⁻¹²⁸. Si la única firma falsa es la primera (z_1 = 1), el lote se rechaza siempre. *Corrección del 10/12/2026:* antes se usaba `getrandbits(128) | 1`, que solo da 2¹²⁷ valores impares (cota 2⁻¹²⁷, no 2⁻¹²⁸); ahora se muestrea de forma uniforme.
- **Caso x(R) = r + n.** En P-256, n < p, así que x(R) puede ser r o r + n (probabilidad ≈ 2⁻¹²⁸ con firmas reales). Como en forma comprimida `rSig` transmite la coordenada x de R y no r, el modelo descomprime R desde esa x y comprueba después que x(R) mod n = r. *Corrección del 10/12/2026:* antes descomprimía desde r y habría rechazado esas firmas válidas. Los cambios de esta fecha no alteran el recuento de operaciones (S(n) idéntica en una ejecución de comprobación).
- `test_lotes.py` comprueba con firmas reales de `cryptography` que un lote válido se acepta, que basta una firma alterada en un bit para rechazarlo, que sin z_i aleatorios dos firmas falsas que se compensan pasarían, que una firma construida con x(R) = r + n la aceptan `cryptography`, el modelo individual y el lote, y que los z_i no están forzados a ser impares.

> **Qué es medida y qué es modelo.** S(n) es un **recuento teórico** de multiplicaciones en F_p, no un tiempo medido: no se ha ejecutado ninguna verificación por lotes optimizada. La fila «Verificaciones/s» se **deriva** de la mediana medida en el Test 5.1 con la ley de Amdahl, t(n) = t_resto + t_ECDSA / S(n), con t_resto = 2,9 µs (parseo y hash, medido) y t_ECDSA = 53,2 − 2,9 µs. Por ejemplo, para n = 64: 2,9 + 50,3 / 2,03 ≈ 27,7 µs → ≈ 36 100 ver/s. Es una estimación del máximo alcanzable, no un rendimiento observado; una implementación real tendría además costes que el recuento no ve (inversos, memoria, aleatoriedad).

La aceleración S(n) es un recuento de operaciones y no depende de la máquina (sale igual en los dos equipos); la fila de verificaciones/s sí, porque aplica S(n) al tiempo medido (Amdahl).

| Tamaño del lote n | 1 | 8 | 16 | 32 | **64** | 128 | 256 | 1024 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Aceleración ECDSA, R comprimido | 0,51 | 1,27 | 1,50 | 1,78 | **2,03** | 2,57 | 2,83 | 3,51 |
| Aceleración ECDSA, R sin comprimir | 0,54 | 1,43 | 1,73 | 2,10 | 2,46 | 3,30 | 3,73 | 5,02 |
| 10 mensajes por emisor (R comprimido) | 0,51 | 1,26 | 1,52 | 2,12 | 2,87 | 3,52 | 4,52 | |
| Verificaciones/s en 1 núcleo, equipo propio | 9 902 | 23 524 | 27 475 | 32 090 | **36 130** | 44 510 | 48 297 | 58 061 |
| Verificaciones/s en 1 núcleo, nube | 6 754 | 15 810 | 18 936 | 22 050 | 24 933 | 31 064 | 33 926 | 41 286 |

- El lote solo compensa a partir de **n ≈ 8**. Con n = 64 la parte ECDSA va 2,0x más rápida y la verificación completa **1,92x** en el equipo propio (1,96x en la nube: allí el parseo pesa algo menos). Está en línea con la literatura: Karati, Das et al. (2012) obtienen como máximo ~1,7-2x con firmas de emisores distintos (lotes de hasta 8, solo con r) y más de 6x si todas son del mismo emisor. Ed25519, diseñado para lotes, logra ~2x con lotes de 64 (Bernstein et al., 2011).
- La **descompresión de R** (una raíz cuadrada en F_p, ~270 multiplicaciones por firma) se come buena parte de la ganancia: enviar R sin comprimir (+32 B por mensaje) daría 2,46x con n = 64, a cambio de más ocupación del canal.
- **Latencia**: el canal entrega como mucho ~1 120 mensajes/s (CBR 0,6), así que un lote de 64 tarda 57 ms en llenarse (+1,8 ms de cálculo). Con un presupuesto de 100 ms por CAM, n = 64 es el mayor lote razonable.
- **Firmas inválidas**: si el lote falla hay que encontrar las culpables (búsqueda binaria). Con n = 64 el lote deja de compensar con solo **~0,7 % de mensajes inválidos**, y con un 10 % cuesta 3,6x más que verificar uno a uno. Un atacante que inyecte firmas falsas anula la ventaja: hace falta volver a la verificación individual cuando sube la tasa de fallos.

### 4. Número máximo de vehículos (equipo propio)

| Escenario | V (ver/s) | f = 1 | f = 2 | f = 5 | f = 10 | f máx. en atasco (1 029 veh.) |
|---|---:|---:|---:|---:|---:|---:|
| P-256, 1 núcleo | 18 797 | 18 796 | 9 398 | 3 759 | **1 879** | 18,3 Hz |
| P-256, 20 núcleos lógicos (8,96x medido) | 168 498 | 168 497 | 84 248 | 33 699 | 16 849 | 163,8 Hz |
| P-256, 1 núcleo + lotes de 64 (modelo) | 36 130 | 36 130 | 18 065 | 7 226 | 3 613 | 35,1 Hz |
| P-256, certificado sin caché, 1 núcleo | 7 622 | 7 621 | 3 810 | 1 524 | 762 | 7,4 Hz |
| Brainpool P256r1, 1 núcleo | 4 427 | 4 426 | 2 213 | 885 | **442** | 4,3 Hz |
| *Canal ITS-G5, CBR 0,6 (digest)* | | *1 119* | *560* | *224* | *112* | |

Ocupación de un núcleo para verificar todo lo que puede entregar un canal (1 119 mensajes/s con CBR 0,6; 1 866 saturado): P-256 **6,0 %** (9,9 % saturado), certificado sin caché 14,7 % (24,5 %), Brainpool **25,3 %** (42,1 %), P-256 con lotes 3,1 % (5,2 %).

En la nube (4 vCPU) un núcleo con P-256 da 12 695 ver/s (1 269 vehículos a 10 Hz), Brainpool 3 434 (343) y 4 núcleos 50 778 (5 077).

Conclusiones:
- **Con P-256, un núcleo verifica los mensajes de ~1 880 vehículos a 10 Hz** (1 270 en la nube), más que los que caben físicamente en una intersección en atasco (~1 030 en 300 m). Con Brainpool o sin caché de certificados, un núcleo solo atiende 442-762 vehículos a 10 Hz: en un atasco harían falta 2-3 núcleos.
- **El límite real es el canal**: un canal ITS-G5 solo transporta ~1 120 mensajes/s con CBR 0,6 (~1 870 saturado), es decir, 112 vehículos a 10 Hz. Verificar esa tasa ocupa el 6,0 % de un núcleo con P-256, el 14,7 % sin caché y el 25,3 % con Brainpool. DCC reduce f mucho antes de que la CPU sea el cuello de botella.
- La CPU puede pasar a ser el límite con varios canales, C-V2X (más capacidad radio), hardware embebido más lento que estos equipos (una OBU con un procesador ARM de bajo consumo puede ser varias veces más lenta; no se ha medido) o si la CPU es compartida con otras tareas (ρ < 1). Para esos casos, **paralelizar con procesos** es la opción sencilla, que en el equipo propio escala linealmente hasta 6 procesos y llega a ~9x (aunque en una ejecución anterior en modo «Ahorro de energía» se quedó en ~4,5x); los **lotes** dan ~1,9x adicionales en el mejor caso, pero exigen enviar R comprimido, añaden latencia y son frágiles ante firmas inválidas. Otras opciones, no evaluadas aquí, son un acelerador criptográfico hardware y la verificación bajo demanda (verificar solo los mensajes que la aplicación va a usar).

### Sensibilidad a las hipótesis del canal
El número de vehículos por canal depende de dos hipótesis sin valor normativo: la carga útil del CAM (200 B) y el CBR de referencia (0,6). `src/sensibilidad_canal.py` las varía (100/200/300 B y CBR 0,4/0,6/1,0) con las verificaciones/s ya medidas (`docs/datos/escalabilidad.json`) y el modelo de capa física de `canal.py`; no mide nada nuevo. Supone que el coste de verificar no depende de la carga útil (solo cambia el SHA-256 de los datos, menos de 1 µs por cada 100 B frente a ~50 µs de ECDSA). *Holgura* = V / mensajes/s del canal: cuántas veces más lento tendría que ser el equipo para que la CPU pasase a ser el límite. Equipo propio, un núcleo, mensaje con digest:

| Carga útil (B) | Mensaje (B) | CBR | Mensajes/s del canal | N canal a 10 Hz | CPU P-256 | CPU Brainpool | Holgura P-256 | Holgura Brainpool |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 188 | 0,4 | 980 | 98 | 5,2 % | 22,1 % | 19,2x | 4,5x |
| 100 | 188 | 0,6 | 1471 | 147 | 7,8 % | 33,2 % | 12,8x | 3,0x |
| 100 | 188 | 1,0 | 2451 | 245 | 13,0 % | 55,4 % | 7,7x | 1,8x |
| 200 | 288 | 0,4 | 746 | 75 | 4,0 % | 16,9 % | 25,2x | 5,9x |
| 200 **(base)** | 288 | 0,6 | 1119 | 112 | 6,0 % | 25,3 % | 16,8x | 4,0x |
| 200 | 288 | 1,0 | 1866 | 187 | 9,9 % | 42,1 % | 10,1x | 2,4x |
| 300 | 388 | 0,4 | 595 | 60 | 3,2 % | 13,4 % | 31,6x | 7,4x |
| 300 | 388 | 0,6 | 893 | 89 | 4,8 % | 20,2 % | 21,1x | 5,0x |
| 300 | 388 | 1,0 | 1488 | 149 | 7,9 % | 33,6 % | 12,6x | 3,0x |

- El canal admite entre **60 y 245 vehículos a 10 Hz** según la combinación (112 en el caso base).
- En el peor caso para la CPU (CAM de 100 B y canal saturado, 2 451 mensajes/s), verificar ocupa el **13 % de un núcleo con P-256** y el **55 % con Brainpool**: la conclusión «el límite es el canal» se mantiene en las 9 combinaciones, aunque con Brainpool el margen baja a 1,8 veces (con la ejecución anterior del equipo propio, 18 % y 78 %, margen de 1,3 veces).
- Con los datos de la nube el resultado es el mismo (peor caso: 19 % con P-256, 71 % con Brainpool).

```
python src\sensibilidad_canal.py --json=docs\datos\sensibilidad_canal.json
python src\sensibilidad_canal.py --datos=docs\datos\escalabilidad_nube.json
```

## Origen de cada cifra

| Tabla o cifra | Comando | Máquina | Fecha | Datos guardados |
|---|---|---|---|---|
| Test 1 | `python src/test_basic.py` | Equipo propio | 12/12/2026 | Salida en [`resultados_pc.md`](resultados_pc.md) |
| Test 2 y Test 3, equipo propio | `python src/bench.py 5000 --json=docs/datos/bench.json` | Equipo propio (i7-13700H, Windows 11, Python 3.13.15, cryptography 50.0.2, `openssl` 3.6.1) | 12/12/2026 | `docs/datos/bench.json`; salida en [`resultados_pc.md`](resultados_pc.md); histogramas `docs/figuras/hist_p256.png` y `hist_bp256.png` |
| Test 2 y Test 3, equipo propio, ejecución anterior (citada como comparación) | `python src/bench.py 5000` | Equipo propio | ver historial de `docs/resultados.md` | Solo salida en pantalla; no se guardó JSON |
| Test 3, nube | `python src/bench.py 5000` | Contenedor en la nube (4 vCPU, Linux, Python 3.13.18, cryptography 50.0.1, `openssl` 3.0.13) | 01/12/2026 | Solo salida en pantalla |
| Test 4, equipo propio | `python src/test_cert.py`, `python src/bench_cert.py 5000` | Equipo propio | 12/12/2026 | Salida en [`resultados_pc.md`](resultados_pc.md) |
| Test 4, nube | `python src/test_cert.py`, `python src/bench_cert.py 5000` | Contenedor en la nube (Xeon 2,3 GHz) | 01/12/2026 | Solo salida en pantalla |
| Test 5, equipo propio (tablas 1-4 y figuras `escalabilidad_*.png`) | `python src/escalabilidad.py 5000 --json=docs/datos/escalabilidad.json` | Equipo propio | 12/12/2026 | `docs/datos/escalabilidad.json` (se generó como `escalabilidad_comp.json` y se renombró) |
| Test 5, equipo propio, ejecución anterior (citada como comparación) | `python src/escalabilidad.py 5000 --json=docs/datos/escalabilidad.json` | Equipo propio | 02/12/2026 | `docs/datos/escalabilidad_anterior.json` |
| Sensibilidad del canal, equipo propio | `python src/sensibilidad_canal.py --json=docs/datos/sensibilidad_canal.json` | No mide: usa `docs/datos/escalabilidad.json` | 12/12/2026 | `docs/datos/sensibilidad_canal.json` |
| Comprobación en la nube | Reproducción limpia del README | Contenedor en la nube (Xeon 2,1 GHz, 4 vCPU) | 12/12/2026 | [`resultados_nube.md`](resultados_nube.md) y `docs/datos/comprobacion_nube/` |
| Test 5, nube | `python src/escalabilidad.py 5000 --json=docs/datos/escalabilidad_nube.json` | Contenedor en la nube (4 vCPU Xeon 2,1 GHz) | 01/12/2026 | `docs/datos/escalabilidad_nube.json` |
| Notebook | `notebooks/demo_pruebas.ipynb` | Cualquiera | — | No es fuente de ninguna cifra publicada: es una demostración con menos repeticiones |

Las tablas de los Tests 2-3 del equipo propio tienen JSON (`docs/datos/bench.json`); las del Test 4 no, porque `bench_cert.py` no lo genera: su salida está copiada en [`resultados_pc.md`](resultados_pc.md). Las cifras de la memoria salen de estas mismas ejecuciones del equipo propio.
