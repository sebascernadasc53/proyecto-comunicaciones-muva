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
Firma: ~33100 op/s
Verificación: ~13400 op/s

### Comparación con openssl:
``` bash
=== COMPARACIÓN Python vs openssl ===
  Cociente = ops/s de Python ÷ ops/s de openssl.
    firmar    : 0.83x   sobrecarga ≈ +5.0 µs por firma     (+17 %)
    verificar : 0.93x   sobrecarga ≈ +5.6 µs por verificación (+7 %)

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
Entorno: `openssl` de línea de comandos 3.6.1; `cryptography` 50.0.2 (trae su propio OpenSSL).

| Curva | Operación | Mediana (µs) | p5 (µs) | p95 (µs) | op/s (mediana) | openssl speed (op/s) | Python ÷ openssl |
|---|---|---:|---:|---:|---:|---:|---:|
| NIST P-256 | firmar | 30.0 | 29.8 | 30.7 | 33 333 | 42 551 | 0.78x |
| NIST P-256 | verificar | 74.9 | 74.3 | 85.8 | 13 351 | 13 588 | 0.98x |
| Brainpool P256r1 | firmar | 328.6 | 316.9 | 408.1 | 3 043 | 3 342 | 0.91x |
| Brainpool P256r1 | verificar | 314.2 | 309.8 | 348.6 | 3 183 | 3 338 | 0.95x |

Cociente Brainpool / P-256 (medianas): firmar 10.95x, verificar 4.19x.

Los histogramas de esta ejecución (firma arriba, verificación abajo) están en `docs/figuras/hist_p256.png`
y `docs/figuras/hist_bp256.png`; `bench.py` los regenera en cada ejecución.

Una ejecución anterior en el mismo equipo dio cifras más lentas y dispersas (P-256 verificar 108.9 µs,
Brainpool verificar 387.4 µs, p95 de Brainpool hasta 852 µs), probablemente por carga de fondo o ahorro
de energía; el cociente entre curvas fue parecido (9.7x firmar, 3.6x verificar). Se toma como referencia
la ejecución más limpia, que además coincide con `openssl speed` dentro de un 22 %.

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
  V2X lo relevante es la verificación: en el equipo propio un núcleo pasa de ~13 400 (P-256) a ~3 200
  (Brainpool) verificaciones/s.
- El motivo no es la seguridad (ambas ofrecen ~128 bits) sino la implementación: OpenSSL tiene para P-256
  código optimizado específico (`ecp_nistz256`, con ensamblador y tablas precalculadas para la firma),
  mientras que Brainpool usa la aritmética genérica de curvas en campos primos. Por eso la firma, que
  aprovecha las tablas precalculadas del punto base, gana mucho más en P-256 que la verificación.
- **Qué compara exactamente el contraste con OpenSSL.** `cryptography` usa OpenSSL como motor criptográfico, así que no es una implementación totalmente independiente: lo que se contrasta es la *medición* (el bucle de Python, el temporizador y la mediana) frente a la herramienta de medida de OpenSSL. Además las operaciones no son idénticas: `openssl speed` firma y verifica un resumen fijo, mientras que el script construye el mensaje, calcula dos SHA-256 y codifica r y s en cada llamada. Por eso sirve para descartar errores de orden de magnitud y estimar la sobrecarga de Python, no como validación independiente de la implementación ECDSA.
- Python y `openssl speed` quedan entre 0.78x y 0.98x en el equipo propio (±20 % en la nube), lejos del
  orden de magnitud que obligaría a revisar la medición. La mayor diferencia es la firma P-256 (+6.5 µs,
  22 %): es la sobrecarga fija por llamada (construir el mensaje, dos SHA-256, codificar r/s), que pesa
  más cuanto más rápida es la operación; en verificación la sobrecarga es de solo 1-15 µs (2-5 %).
- La dispersión es mayor en Brainpool (p95/p5 = 1.29 al firmar y 1.13 al verificar, frente a 1.03 y
  1.15 en P-256). Los histogramas muestran un pico estrecho junto al mínimo y una cola larga a la
  derecha (en la firma Brainpool llega a ~500 µs), compatible con interrupciones del sistema y cambios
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
Entorno: el mismo del Test 3 (`cryptography` 50.0.2).

| Operación | Mediana (µs) | p5 (µs) | p95 (µs) | op/s |
|---|---:|---:|---:|---:|
| Firmar (digest) | 30,7 | 29,5 | 38,4 | 32 573 |
| Firmar (certificado) | 48,3 | 35,3 | 64,4 | 20 704 |
| Verificar con digest (certificado en caché) | 85,8 | 79,8 | 124,0 | 11 662 |
| Verificar con certificado, caché acierta | 81,3 | 76,0 | 114,8 | 12 300 |
| Verificar con certificado, sin caché | 188,6 | 182,3 | 254,2 | 5 302 |
| Verificar con certificado, primer contacto | 194,3 | 183,9 | 279,4 | 5 147 |
| · HashedId8 del certificado (SHA-256) | 0,8 | 0,8 | 0,9 | |
| · Validar certificado (firma de la AA + descompresión del punto) | 101,5 | 100,8 | 112,1 | |

Firmar con certificado hace el mismo trabajo criptográfico que firmar con digest (solo cambia qué bytes se concatenan), así que la diferencia de 30,7 frente a 48,3 µs es ruido de esta ejecución: su p5 (35,3 µs) está cerca del de digest y en la nube las dos cuestan lo mismo. Por la misma razón, digest y "certificado con acierto de caché" son indistinguibles (85,8 frente a 81,3 µs): el parseo y el SHA-256 del certificado cuestan <1 µs. Lo que encarece el certificado completo es **validarlo** (una segunda verificación ECDSA, ~2,2x el coste por mensaje), y eso solo ocurre en el primer contacto con cada emisor o si no hay caché.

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

Las cifras absolutas son ~25-30 % mejores que en el equipo propio, pero las proporciones se mantienen: sin caché la verificación cuesta ~2,2-2,4x y el parseo del certificado es despreciable.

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
| Siempre digest | 1 | 0,054 % | 1119 | 1866 | 11 662 | 15 841 |
| Siempre certificado (con caché) | 1 | 0,070 % | 852 | 1420 | 12 300 | 15 657 |
| Siempre certificado (sin caché) | 1 | 0,070 % | 852 | 1420 | 5 302 | 6 445 |
| Siempre digest | 10 | 0,536 % | 112 | 187 | 1 166 | 1 584 |
| Siempre certificado (con caché) | 10 | 0,704 % | 85 | 142 | 1 230 | 1 566 |
| Siempre certificado (sin caché) | 10 | 0,704 % | 85 | 142 | 530 | 645 |
| ETSI: 1 certificado/s, resto digest (con caché) | 10 | 0,553 % | 109 | 181 | 1 172 | 1 582 |

Conclusiones:
- Con estas hipótesis **el límite es el canal, no la CPU**, en las dos máquinas: a 10 Hz caben ~85-112 vehículos por canal con CBR 0,6, mientras que un núcleo del equipo propio podría verificar los mensajes de ~1 170 (o ~530 si validase el certificado en cada mensaje).
- Enviar siempre el certificado reduce la capacidad del canal un **24 %** (112 → 85 vehículos a 10 Hz). La política de ETSI (certificado una vez por segundo) recupera casi todo: 109 vehículos, solo un 3 % menos que digest puro. A 1 Hz la política ETSI equivale a enviar siempre el certificado.
- La caché de certificados es imprescindible si se envía el certificado completo: sin ella el coste de verificación se multiplica por ~2,2-2,4.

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

Genera `docs/figuras/escalabilidad_nmax.png`, `escalabilidad_paralelo.png` y `escalabilidad_lotes.png`. Las cifras principales son del **equipo propio** (portátil con Intel Core i7-13700H: 6 núcleos de rendimiento con Hyper-Threading + 8 de eficiencia = 20 hilos; Windows 11, Python 3.13.15, cryptography 50.0.2 con OpenSSL 4.0.3; ejecución del 02/12/2026), con los datos completos en `docs/datos/escalabilidad.json`. Como contraste se dan las del contenedor en la nube (4 vCPU Xeon 2,1 GHz, Python 3.13.18, cryptography 50.0.2 con OpenSSL 4.0.3, `openssl speed ecdsap256` = 14 464 verificaciones/s), con los datos completos en `docs/datos/escalabilidad_nube.json`.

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
| P-256, digest | 75,1 | 74,6 | 92,9 | 13 316 | 78,8 |
| · parte que no es ECDSA (parseo + 2 SHA-256) | 5,2 | 5,0 | 5,4 | | 2,5 |
| Brainpool P256r1, digest | 317,4 | 312,4 | 379,6 | 3 151 | 291,2 |
| P-256, certificado sin caché | 183,5 | 182,5 | 192,2 | 5 450 | 192,2 |

- Las cifras coinciden con el Test 3 en el mismo equipo (P-256 74,9 µs, Brainpool 314,2 µs) y con `openssl speed` (13 588 verificaciones/s de P-256).
- La parte que no es ECDSA es el 7 % del coste (3 % en la nube): es lo único que los lotes no pueden acelerar.
- Una ejecución anterior en el mismo equipo dio una mediana de P-256 de 102,8 µs con p5 de 74,7 µs (distribución bimodal, probablemente por cambios de núcleo o de frecuencia durante la medida). Se toma como referencia esta ejecución, más limpia.

### 2. Verificación en paralelo (P-256, 2 s por punto, mediana de 3)

| Procesos / hilos | Procesos (ver/s) | Aceleración | Hilos (ver/s) | Aceleración |
|---:|---:|---:|---:|---:|
| 1 | 13 073 | 1,00x | 13 129 | 1,00x |
| 2 | 25 235 | 1,93x | 25 693 | 1,97x |
| 4 | 39 406 | 3,01x | 39 957 | 3,06x |
| 6 | 41 180 | 3,15x | 37 208 | 2,85x |
| 8 | 49 678 | 3,80x | 35 775 | 2,74x |
| 12 | 53 660 | 4,10x | 35 857 | 2,74x |
| 16 | 56 771 | 4,34x | 34 949 | 2,67x |
| 18 | 44 671 | 3,42x | 29 750 | 2,28x |
| 20 | 58 583 | **4,48x** | 35 454 | 2,71x |

Contraste en la nube (4 vCPU): 4,13x con 4 procesos y 2,76x con 4 hilos.

- Con 2 procesos la escala es casi lineal (1,93x), pero a partir de 4 crece mucho más despacio y con 20 procesos se queda en **~58 600 ver/s (4,5x)**, aunque el equipo tenga 20 hilos. Una ejecución anterior dio una curva parecida (máximo 4,8x con 18 procesos). Es coherente con la arquitectura del i7-13700H ([ficha de Intel](https://www.intel.com/content/www/us/en/products/sku/232128/intel-core-i713700h-processor-24m-cache-up-to-5-00-ghz/specifications.html)), aunque no se ha aislado cada efecto:
  - Solo hay **6 núcleos de rendimiento físicos** (P-cores, hasta 5,0 GHz). Los 20 "núcleos lógicos" son 12 hilos de esos 6 P-cores más 8 núcleos de eficiencia (E-cores, hasta 3,7 GHz y con menos rendimiento por ciclo).
  - Los dos hilos Hyper-Threading de un P-core comparten sus unidades de ejecución: en una operación de cálculo intensivo como ECDSA, el segundo hilo aporta poco.
  - Es un procesador de portátil (45 W de potencia base, 115 W de turbo máximo): con 1-2 núcleos activos funcionan a la frecuencia máxima, pero con todos ocupados la frecuencia de cada uno baja por los límites de potencia y temperatura.
  - El resto del sistema (Windows, otras aplicaciones) sigue usando CPU. Los saltos puntuales (p. ej. 44 671 con 18) son ruido de estas mismas causas y del reparto de procesos que hace el planificador entre P-cores y E-cores.
- Con **hilos** escala igual que con procesos hasta 4 (`cryptography` libera el GIL durante la operación de OpenSSL), pero a partir de ahí se estanca en ~35 000 ver/s (2,7x): el parseo y el hash en Python retienen el GIL. Para paralelizar la verificación en Python hay que usar procesos.
- En el modelo, el escenario "20 núcleos" usa la aceleración medida con 20 procesos (4,48x), no 20x.

### 3. Verificación por lotes
`cryptography` (y la API de OpenSSL) **no implementan verificación por lotes de ECDSA**, así que se ha modelado. `src/lotes_ecc.py` implementa en Python puro sobre P-256, contando las multiplicaciones en F_p:
- **Verificación individual** imitando a OpenSSL (`ecp_nistz256`): u1·G con tabla precalculada (ventanas de 7 bits) y u2·Q con ventana con signo de 5 bits. Cuesta ≈ 3 390 multiplicaciones.
- **Verificación por lotes** con el test de exponentes pequeños de Bellare-Garay-Rabin sobre la ecuación de ECDSA\* (Antipa et al.): (Σ z_i·e_i·w_i)·G + Σ (z_i·r_i·w_i)·Q_i − Σ z_i·R_i = O, con z_1 = 1, z_i uniformes en {1, …, 2¹²⁸ − 1} y la suma multiescalar con el método de Pippenger. ECDSA estándar solo transmite r = x(R) mod n; para conocer R hay que enviar el punto. IEEE 1609.2 lo permite: la firma `EcdsaP256Signature` lleva `rSig` como `EccP256CurvePoint`, que puede ser `x-only` (el entero r) o el punto R `compressed-y-0/1` o sin comprimir, a elección del emisor «to allow for fast verification» (ver [`referencias_normativas.md`](referencias_normativas.md), filas 4 y 5).
- **Cota de aceptación falsa.** P-256 tiene orden primo n y cofactor 1, y el receptor comprueba que cada R_i está en la curva. Si una firma i ≥ 2 es falsa, deja en la ecuación un error D_i ≠ O de orden n; fijados los demás coeficientes, solo un valor de z_i mod n anula la suma, y como 2¹²⁸ < n los 2¹²⁸ − 1 valores posibles son distintos mod n. Por tanto un lote con alguna firma falsa se acepta con probabilidad ≤ 1/(2¹²⁸ − 1) ≈ 2⁻¹²⁸. Si la única firma falsa es la primera (z_1 = 1), el lote se rechaza siempre. *Corrección del 10/12/2026:* antes se usaba `getrandbits(128) | 1`, que solo da 2¹²⁷ valores impares (cota 2⁻¹²⁷, no 2⁻¹²⁸); ahora se muestrea de forma uniforme.
- **Caso x(R) = r + n.** En P-256, n < p, así que x(R) puede ser r o r + n (probabilidad ≈ 2⁻¹²⁸ con firmas reales). Como en forma comprimida `rSig` transmite la coordenada x de R y no r, el modelo descomprime R desde esa x y comprueba después que x(R) mod n = r. *Corrección del 10/12/2026:* antes descomprimía desde r y habría rechazado esas firmas válidas. Los cambios de esta fecha no alteran el recuento de operaciones (S(n) idéntica en una ejecución de comprobación).
- `test_lotes.py` comprueba con firmas reales de `cryptography` que un lote válido se acepta, que basta una firma alterada en un bit para rechazarlo, que sin z_i aleatorios dos firmas falsas que se compensan pasarían, que una firma construida con x(R) = r + n la aceptan `cryptography`, el modelo individual y el lote, y que los z_i no están forzados a ser impares.

> **Qué es medida y qué es modelo.** S(n) es un **recuento teórico** de multiplicaciones en F_p, no un tiempo medido: no se ha ejecutado ninguna verificación por lotes optimizada. La fila «Verificaciones/s» se **deriva** de la mediana medida en el Test 5.1 con la ley de Amdahl, t(n) = t_resto + t_ECDSA / S(n), con t_resto = 5,2 µs (parseo y hash, medido) y t_ECDSA = 75,1 − 5,2 µs. Por ejemplo, para n = 64: 5,2 + 69,9 / 2,03 ≈ 39,6 µs → ≈ 25 200 ver/s. Es una estimación del máximo alcanzable, no un rendimiento observado; una implementación real tendría además costes que el recuento no ve (inversos, memoria, aleatoriedad).

La aceleración S(n) es un recuento de operaciones y no depende de la máquina (sale igual en los dos equipos); la fila de verificaciones/s sí, porque aplica S(n) al tiempo medido (Amdahl).

| Tamaño del lote n | 1 | 8 | 16 | 32 | **64** | 128 | 256 | 1024 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Aceleración ECDSA, R comprimido | 0,52 | 1,26 | 1,51 | 1,78 | **2,03** | 2,57 | 2,83 | 3,51 |
| Aceleración ECDSA, R sin comprimir | 0,55 | 1,41 | 1,74 | 2,10 | 2,46 | 3,30 | 3,73 | 5,02 |
| 10 mensajes por emisor (R comprimido) | 0,52 | 1,26 | 1,51 | 2,11 | 2,87 | 3,52 | 4,53 | |
| Verificaciones/s en 1 núcleo, equipo propio | 7 181 | 16 535 | 19 425 | 22 454 | **25 216** | 30 843 | 33 426 | 39 831 |
| Verificaciones/s en 1 núcleo, nube | 6 754 | 15 810 | 18 936 | 22 050 | 24 933 | 31 064 | 33 926 | 41 286 |

- El lote solo compensa a partir de **n ≈ 8**. Con n = 64 la parte ECDSA va 2,0x más rápida y la verificación completa **1,89x** en el equipo propio (1,96x en la nube: allí el parseo pesa menos). Está en línea con la literatura: Karati, Das et al. (2012) obtienen como máximo ~1,7-2x con firmas de emisores distintos (lotes de hasta 8, solo con r) y más de 6x si todas son del mismo emisor. Ed25519, diseñado para lotes, logra ~2x con lotes de 64 (Bernstein et al., 2011).
- La **descompresión de R** (una raíz cuadrada en F_p, ~270 multiplicaciones por firma) se come buena parte de la ganancia: enviar R sin comprimir (+32 B por mensaje) daría 2,46x con n = 64, a cambio de más ocupación del canal.
- **Latencia**: el canal entrega como mucho ~1 120 mensajes/s (CBR 0,6), así que un lote de 64 tarda 57 ms en llenarse (+2,5 ms de cálculo). Con un presupuesto de 100 ms por CAM, n = 64 es el mayor lote razonable.
- **Firmas inválidas**: si el lote falla hay que encontrar las culpables (búsqueda binaria). Con n = 64 el lote deja de compensar con solo **~0,7 % de mensajes inválidos**, y con un 10 % cuesta 3,6x más que verificar uno a uno. Un atacante que inyecte firmas falsas anula la ventaja: hace falta volver a la verificación individual cuando sube la tasa de fallos.

### 4. Número máximo de vehículos (equipo propio)

| Escenario | V (ver/s) | f = 1 | f = 2 | f = 5 | f = 10 | f máx. en atasco (1 029 veh.) |
|---|---:|---:|---:|---:|---:|---:|
| P-256, 1 núcleo | 13 316 | 13 315 | 6 657 | 2 663 | **1 331** | 12,9 Hz |
| P-256, 20 núcleos lógicos (4,48x medido) | 59 669 | 59 669 | 29 834 | 11 933 | 5 966 | 58,0 Hz |
| P-256, 1 núcleo + lotes de 64 (modelo) | 25 216 | 25 216 | 12 608 | 5 043 | 2 521 | 24,5 Hz |
| P-256, certificado sin caché, 1 núcleo | 5 450 | 5 449 | 2 724 | 1 089 | 544 | 5,3 Hz |
| Brainpool P256r1, 1 núcleo | 3 151 | 3 150 | 1 575 | 630 | **315** | 3,1 Hz |
| *Canal ITS-G5, CBR 0,6 (digest)* | | *1 119* | *560* | *224* | *112* | |

Ocupación de un núcleo para verificar todo lo que puede entregar un canal (1 119 mensajes/s con CBR 0,6; 1 866 saturado): P-256 **8,4 %** (14,0 % saturado), certificado sin caché 20,5 % (34,2 %), Brainpool **35,5 %** (59,2 %), P-256 con lotes 4,4 % (7,4 %).

En la nube (4 vCPU) un núcleo con P-256 da 12 695 ver/s (1 269 vehículos a 10 Hz), Brainpool 3 434 (343) y 4 núcleos 50 778 (5 077).

Conclusiones:
- **Con P-256, un núcleo verifica los mensajes de ~1 330 vehículos a 10 Hz** (1 270 en la nube), más que los que caben físicamente en una intersección en atasco (~1 030 en 300 m). Con Brainpool o sin caché de certificados, un núcleo solo atiende 315-544 vehículos a 10 Hz: en un atasco harían falta 2-4 núcleos.
- **El límite real es el canal**: un canal ITS-G5 solo transporta ~1 120 mensajes/s con CBR 0,6 (~1 870 saturado), es decir, 112 vehículos a 10 Hz. Verificar esa tasa ocupa el 8,4 % de un núcleo con P-256, el 20,5 % sin caché y el 35,5 % con Brainpool. DCC reduce f mucho antes de que la CPU sea el cuello de botella.
- La CPU puede pasar a ser el límite con varios canales, C-V2X (más capacidad radio), hardware embebido más lento que estos equipos (una OBU con un procesador ARM de bajo consumo puede ser varias veces más lenta; no se ha medido) o si la CPU es compartida con otras tareas (ρ < 1). Para esos casos, **paralelizar con procesos** es la opción sencilla, aunque en el equipo propio satura en ~4,5x; los **lotes** dan ~1,9x adicionales en el mejor caso, pero exigen enviar R comprimido, añaden latencia y son frágiles ante firmas inválidas. Otras opciones, no evaluadas aquí, son un acelerador criptográfico hardware y la verificación bajo demanda (verificar solo los mensajes que la aplicación va a usar).

### Sensibilidad a las hipótesis del canal
El número de vehículos por canal depende de dos hipótesis sin valor normativo: la carga útil del CAM (200 B) y el CBR de referencia (0,6). `src/sensibilidad_canal.py` las varía (100/200/300 B y CBR 0,4/0,6/1,0) con las verificaciones/s ya medidas (`docs/datos/escalabilidad.json`) y el modelo de capa física de `canal.py`; no mide nada nuevo. Supone que el coste de verificar no depende de la carga útil (solo cambia el SHA-256 de los datos, menos de 1 µs por cada 100 B frente a ~75 µs de ECDSA). *Holgura* = V / mensajes/s del canal: cuántas veces más lento tendría que ser el equipo para que la CPU pasase a ser el límite. Equipo propio, un núcleo, mensaje con digest:

| Carga útil (B) | Mensaje (B) | CBR | Mensajes/s del canal | N canal a 10 Hz | CPU P-256 | CPU Brainpool | Holgura P-256 | Holgura Brainpool |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 188 | 0,4 | 980 | 98 | 7,4 % | 31,1 % | 13,6x | 3,2x |
| 100 | 188 | 0,6 | 1471 | 147 | 11,0 % | 46,7 % | 9,1x | 2,1x |
| 100 | 188 | 1,0 | 2451 | 245 | 18,4 % | 77,8 % | 5,4x | 1,3x |
| 200 | 288 | 0,4 | 746 | 75 | 5,6 % | 23,7 % | 17,8x | 4,2x |
| 200 **(base)** | 288 | 0,6 | 1119 | 112 | 8,4 % | 35,5 % | 11,9x | 2,8x |
| 200 | 288 | 1,0 | 1866 | 187 | 14,0 % | 59,2 % | 7,1x | 1,7x |
| 300 | 388 | 0,4 | 595 | 60 | 4,5 % | 18,9 % | 22,4x | 5,3x |
| 300 | 388 | 0,6 | 893 | 89 | 6,7 % | 28,3 % | 14,9x | 3,5x |
| 300 | 388 | 1,0 | 1488 | 149 | 11,2 % | 47,2 % | 8,9x | 2,1x |

- El canal admite entre **60 y 245 vehículos a 10 Hz** según la combinación (112 en el caso base).
- En el peor caso para la CPU (CAM de 100 B y canal saturado, 2 451 mensajes/s), verificar ocupa el **18 % de un núcleo con P-256** y el **78 % con Brainpool**: la conclusión «el límite es el canal» se mantiene en las 9 combinaciones, aunque con Brainpool el margen baja a 1,3 veces.
- Con los datos de la nube el resultado es el mismo (peor caso: 19 % con P-256, 71 % con Brainpool).

```
python src\sensibilidad_canal.py --json=docs\datos\sensibilidad_canal.json
python src\sensibilidad_canal.py --datos=docs\datos\escalabilidad_nube.json
```

## Origen de cada cifra

| Tabla o cifra | Comando | Máquina | Fecha | Datos guardados |
|---|---|---|---|---|
| Test 1 | `python src/test_basic.py` | Equipo propio | — | Solo salida en pantalla |
| Test 2 y Test 3, equipo propio | `python src/bench.py 5000` | Equipo propio (i7-13700H, Windows 11, Python 3.13.15, cryptography 50.0.2, `openssl` 3.6.1) | ver historial de `docs/resultados.md` | Salida en pantalla copiada aquí; histogramas `docs/figuras/hist_p256.png` y `hist_bp256.png`. No se guardó JSON |
| Test 3, nube | `python src/bench.py 5000` | Contenedor en la nube (4 vCPU, Linux, Python 3.13.18, cryptography 50.0.1, `openssl` 3.0.13) | 01/12/2026 | Solo salida en pantalla |
| Test 4, equipo propio y nube | `python src/test_cert.py`, `python src/bench_cert.py 5000` | Las dos anteriores | 01-02/12/2026 | Solo salida en pantalla |
| Test 5, equipo propio (tablas 1-4 y figuras `escalabilidad_*.png`) | `python src/escalabilidad.py 5000 --json=docs/datos/escalabilidad.json` | Equipo propio | 02/12/2026 | `docs/datos/escalabilidad.json` |
| Test 5, nube | `python src/escalabilidad.py 5000 --json=docs/datos/escalabilidad_nube.json` | Contenedor en la nube (4 vCPU Xeon 2,1 GHz) | 01/12/2026 | `docs/datos/escalabilidad_nube.json` |
| Notebook | `notebooks/demo_pruebas.ipynb` | Cualquiera | — | No es fuente de ninguna cifra publicada: es una demostración con menos repeticiones |

Las tablas de los Tests 2-4 no tienen JSON asociado: si se repiten, conviene lanzar `bench.py` con `--json=` para dejar constancia. Las cifras de la memoria salen de estas mismas ejecuciones del equipo propio.
