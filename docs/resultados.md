# Resultados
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
