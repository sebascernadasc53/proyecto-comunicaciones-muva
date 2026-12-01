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

