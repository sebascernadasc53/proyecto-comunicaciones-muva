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
| NIST P-256 | firmar | 39.5 | 33.1 | 42.5 | 25 316 | 42 360 | 0.60x |
| NIST P-256 | verificar | 108.9 | 92.8 | 137.7 | 9 183 | 13 806 | 0.67x |
| Brainpool P256r1 | firmar | 381.5 | 328.9 | 791.3 | 2 621 | 3 223 | 0.81x |
| Brainpool P256r1 | verificar | 387.4 | 319.4 | 852.5 | 2 581 | 2 089 | 1.24x |

Cociente Brainpool / P-256 (medianas): firmar 9.66x, verificar 3.56x.

Los histogramas de cada curva (firma arriba, verificación abajo) se generan en `docs/figuras/hist_p256.png`
y `docs/figuras/hist_bp256.png` al ejecutar `bench.py`.

### Contraste: contenedor en la nube (x86_64, 4 vCPU, Linux)
Python 3.13.18, cryptography 50.0.1 (OpenSSL 4.0.2); `openssl` de línea de comandos 3.0.13.

| Curva | Operación | Mediana (µs) | p5 (µs) | p95 (µs) | openssl speed (op/s) | Python ÷ openssl |
|---|---|---:|---:|---:|---:|---:|
| NIST P-256 | firmar | 26.6 | 26.1 | 35.5 | 43 342 | 0.87x |
| NIST P-256 | verificar | 75.1 | 73.7 | 96.4 | 13 364 | 1.00x |
| Brainpool P256r1 | firmar | 282.0 | 253.9 | 378.6 | 2 981 | 1.19x |
| Brainpool P256r1 | verificar | 300.0 | 280.0 | 531.4 | 3 242 | 1.03x |

Cociente Brainpool / P-256: firmar 10.61x, verificar 3.99x. El cociente entre curvas se mantiene en
las dos máquinas (~10x firmando, ~3.5-4x verificando), aunque las cifras absolutas cambien.

### Lectura
- **Brainpool es ~3.5-4x más lenta verificando y ~10x más lenta firmando** que P-256. Para un receptor
  V2X lo relevante es la verificación: en el equipo propio un núcleo pasa de ~9 200 (P-256) a ~2 600
  (Brainpool) verificaciones/s.
- El motivo no es la seguridad (ambas ofrecen ~128 bits) sino la implementación: OpenSSL tiene para P-256
  código optimizado específico (`ecp_nistz256`, con ensamblador y tablas precalculadas para la firma),
  mientras que Brainpool usa la aritmética genérica de curvas en campos primos. Por eso la firma, que
  aprovecha las tablas precalculadas del punto base, gana mucho más en P-256 que la verificación.
- Python y `openssl speed` quedan entre 0.6x y 1.24x en el equipo propio (±20 % en la nube), lejos del
  orden de magnitud que obligaría a revisar la medición. En P-256 Python va un 33-40 % por detrás:
  es la sobrecarga fija por llamada (construir el mensaje, dos SHA-256, codificar r/s en DER), que pesa
  más cuanto más rápida es la operación. Que Python verifique Brainpool más rápido que `openssl speed`
  se explica porque `cryptography` trae su propio OpenSSL, de versión distinta al de línea de comandos.
- La dispersión es mayor en Brainpool (p95 ≈ 2.4-2.7x p5 en el equipo propio, frente a ~1.3-1.5x en
  P-256). En los histogramas del contenedor se ve una cola larga y un segundo modo hacia la derecha, compatible con
  interrupciones del sistema y cambios de frecuencia de la CPU durante operaciones más largas; por eso se
  usa la mediana, que es estable entre ejecuciones.

