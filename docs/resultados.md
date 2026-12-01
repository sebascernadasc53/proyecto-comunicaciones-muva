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

### Resultados (contenedor en la nube, x86_64, 4 vCPU, Linux)
Entorno: Python 3.13.18, cryptography 50.0.1 (enlazada con OpenSSL 4.0.2); `openssl` de línea de comandos 3.0.13.
Estas cifras son de una máquina distinta a la del Test 2; para la memoria conviene repetirlas en el equipo propio.

| Curva | Operación | Mediana (µs) | p5 (µs) | p95 (µs) | op/s (mediana) | openssl speed (op/s) | Python ÷ openssl |
|---|---|---:|---:|---:|---:|---:|---:|
| NIST P-256 | firmar | 26.6 | 26.1 | 35.5 | 37 623 | 43 342 | 0.87x |
| NIST P-256 | verificar | 75.1 | 73.7 | 96.4 | 13 314 | 13 364 | 1.00x |
| Brainpool P256r1 | firmar | 282.0 | 253.9 | 378.6 | 3 546 | 2 981 | 1.19x |
| Brainpool P256r1 | verificar | 300.0 | 280.0 | 531.4 | 3 333 | 3 242 | 1.03x |

Una segunda ejecución dio cifras dentro de un ±3 % (P-256 verificar 76.5 µs; Brainpool verificar 306.7 µs).

### Lectura
- **Brainpool es ~4x más lenta verificando y ~10x más lenta firmando** que P-256 (cociente de medianas:
  verificar 3.99x, firmar 10.61x). Para un receptor V2X lo relevante es la verificación: con Brainpool
  un núcleo pasa de ~13 300 a ~3 300 verificaciones/s.
- El motivo no es la seguridad (ambas ofrecen ~128 bits) sino la implementación: OpenSSL tiene para P-256
  código optimizado específico (`ecp_nistz256`, con ensamblador y tablas precalculadas para la firma),
  mientras que Brainpool usa la aritmética genérica de curvas en campos primos. Por eso la firma, que
  aprovecha las tablas precalculadas del punto base, gana mucho más en P-256 que la verificación.
- Python y `openssl speed` coinciden dentro de un ±20 % en las cuatro cifras, así que la medición
  es coherente (muy lejos del orden de magnitud que obligaría a revisarla). Que Python firme Brainpool
  algo más rápido que el `openssl` del sistema se explica porque `cryptography` trae su propio OpenSSL
  (4.0.2) y el de línea de comandos es 3.0.13.
- La dispersión (p95/p5) es mayor en Brainpool, posiblemente por ruido del entorno virtualizado
  junto con operaciones más largas; la mediana es estable entre ejecuciones.

