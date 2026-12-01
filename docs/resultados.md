# Resultados
## Test 1: Firma y verificación
Ejecución de `src\test_basic.py`
Funciona como es de esperar, Emisores desconocidos y alteraciones de un bit no se verifican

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

## Test 3: certificado completo frente a digest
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

### Resultados (Python 3.13.18, cryptography 50.0.1, Intel Xeon 2.3 GHz, 1 hilo, n = 5000, payload = 200 B)
Medianas en µs. `openssl speed ecdsap256` en la misma máquina: 19,3 µs firmar y 60,6 µs verificar, coherente con la cifra de Python.

| Operación | Mediana (µs) | p95 (µs) | op/s |
|---|---:|---:|---:|
| Firmar (digest o certificado: igual coste) | 22,2 | 27,7 | ~45 000 |
| Verificar con digest (certificado en caché) | 63,1 | 79,1 | ~15 800 |
| Verificar con certificado, caché acierta | 63,9 | 95,5 | ~15 700 |
| Verificar con certificado, sin caché | 155,2 | 206,3 | ~6 400 |
| Verificar con certificado, primer contacto | 156,6 | 226,3 | ~6 400 |
| · HashedId8 del certificado (SHA-256) | 0,4 | 0,4 | |
| · Validar certificado (firma de la AA + descompresión del punto) | 81,8 | 101,1 | |

Entre ejecuciones las medianas varían unos ±5 µs, así que digest y "certificado con acierto de caché" son indistinguibles: el parseo y el SHA-256 del certificado cuestan <1 µs. Lo que encarece el certificado completo es **validarlo** (una segunda verificación ECDSA, ~2,4x el coste por mensaje), y eso solo ocurre en el primer contacto con cada emisor o si no hay caché.

| Modo | Mensaje seguro | Trama 802.11p | Tiempo en el aire a 6 Mb/s |
|---|---:|---:|---:|
| Digest | 288 B | 368 B | 536 µs |
| Certificado completo | 413 B | 493 B | 704 µs |

El certificado completo supone **+43 % de tamaño del mensaje seguro y +31 % de tiempo en el aire**.

### Carga de canal y número máximo de vehículos
CBR por vehículo = f · t_aire. N canal = vehículos que caben antes de alcanzar el CBR indicado; N CPU = vehículos cuyos mensajes puede verificar un núcleo dedicado.

| Política | f (Hz) | CBR por vehículo | N canal (CBR 0,6) | N canal (CBR 1) | N CPU |
|---|---:|---:|---:|---:|---:|
| Siempre digest | 1 | 0,054 % | 1119 | 1866 | 15 841 |
| Siempre certificado (con caché) | 1 | 0,070 % | 852 | 1420 | 15 657 |
| Siempre certificado (sin caché) | 1 | 0,070 % | 852 | 1420 | 6 445 |
| Siempre digest | 10 | 0,536 % | 112 | 187 | 1 584 |
| Siempre certificado (con caché) | 10 | 0,704 % | 85 | 142 | 1 566 |
| Siempre certificado (sin caché) | 10 | 0,704 % | 85 | 142 | 645 |
| ETSI: 1 certificado/s, resto digest (con caché) | 10 | 0,553 % | 109 | 181 | 1 582 |

Conclusiones:
- Con estas hipótesis **el límite es el canal, no la CPU**: a 10 Hz caben ~85-112 vehículos por canal con CBR 0,6, mientras que un núcleo podría verificar los mensajes de ~1 600 (o ~650 si validase el certificado en cada mensaje).
- Enviar siempre el certificado reduce la capacidad del canal un **24 %** (112 → 85 vehículos a 10 Hz). La política de ETSI (certificado una vez por segundo) recupera casi todo: 109 vehículos, solo un 3 % menos que digest puro. A 1 Hz la política ETSI equivale a enviar siempre el certificado.
- La caché de certificados es imprescindible si se envía el certificado completo: sin ella el coste de verificación se multiplica por ~2,4.

### Hipótesis del modelo
- Certificado y mensaje con formato propio inspirado en 1609.2 / TS 103 097, no COER. La firma va como r||s (64 B); en 1609.2 `EcdsaP256Signature` ocupa 66 B con los tags del CHOICE.
- Cadena de confianza de un solo nivel: la AA es el ancla de confianza del receptor (en realidad AA → RCA, y la cadena de la AA se valida una vez y se cachea). No se comprueban CRL ni revocación.
- `Time32` calculado como segundos Unix − 1072915200 (2004-01-01), sin segundos intercalares.
- Carga útil del CAM: 200 B. Cabeceras no modeladas en el mensaje seguro: 80 B (MAC 802.11 24 + LLC/SNAP 8 + FCS 4 + GeoNetworking básica 4 + común 8 + SHB 28 + BTP-B 4).
- Capa física ITS-G5 (802.11p) en canal de 10 MHz a 6 Mb/s: 40 µs de preámbulo + SIGNAL y símbolos de 8 µs con 48 bits de datos. Un único canal, sin retransmisiones; el CBR cuenta solo el tiempo en el aire (AIFS y backoff no ocupan el canal pero reducen el máximo práctico, por eso se usa CBR 0,6 como referencia, en torno a donde DCC pasa a estado restrictivo).
- Todos los vehículos se oyen entre sí (intersección densa, sin terminales ocultos) y todos los mensajes recibidos se verifican.
- CPU: un núcleo dedicado solo a verificar, sin verificación por lotes ni aceleración hardware. El coste por mensaje de la política ETSI es la media ponderada de los casos con acierto de caché; el primer contacto con cada vehículo se trata como transitorio.
