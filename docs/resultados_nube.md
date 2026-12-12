# Resultados de la comprobación en la nube (12/12/2026)

> **Nota posterior (12/12/2026):** esta comparación se hizo con la ejecución del equipo propio que era la referencia hasta ese día (ahora en `docs/datos/escalabilidad_anterior.json`). Después se adoptó como referencia una ejecución nueva del equipo propio, un ~40 % más rápida y con los mismos cocientes ([`resultados_pc.md`](resultados_pc.md)); las cifras del «equipo propio» citadas abajo son las anteriores.

Repetición completa de las pruebas y benchmarks siguiendo la sección [Reproducción limpia](../README.md#reproducción-limpia) del README, desde una copia recién clonada de `main` (con los PR #8 y #9), para comprobar las cifras de [`resultados.md`](resultados.md).

**Conclusión:** no hay diferencias significativas. Las tres pruebas funcionales pasan, y todos los cocientes que el README pide reproducir (Brainpool/P-256, certificado/digest, Python/OpenSSL, aceleración por lotes) quedan dentro de un ±7 % de los publicados. Las cifras absolutas de un núcleo coinciden con las del equipo propio dentro de un 5-6 %, y las conclusiones del modelo de escalabilidad (el límite es el canal, no la CPU) no cambian. Las únicas diferencias apreciables son la escala en paralelo (esta máquina tiene 4 vCPU reales y escala casi linealmente, sin el estancamiento del i7-13700H) y los valores absolutos del Test 4 frente a la ejecución anterior en la nube, que se hizo en otro procesador; ninguna afecta a las conclusiones.

## Entorno

| | Esta comprobación | Equipo propio (`resultados.md`) | Nube anterior (`resultados.md`) |
|---|---|---|---|
| CPU | Intel Xeon @ 2,10 GHz, 4 vCPU | i7-13700H, 20 hilos | Xeon 2,1 GHz (Test 5) / 2,3 GHz (Tests 3-4), 4 vCPU |
| Sistema | Linux x86_64 | Windows 11 | Linux x86_64 |
| Python | 3.13.18 (venv nuevo) | 3.13.15 | 3.13.18 |
| `cryptography` | 50.0.2 (OpenSSL 4.0.3) | 50.0.2 (OpenSSL 4.0.3) | 50.0.1 (Tests 3-4) / 50.0.2 (Test 5) |
| `openssl` CLI | 3.0.13 | 3.6.1 | 3.0.13 |

Dependencias instaladas desde `requirements.txt`; `pip check`: sin problemas.

## Comandos ejecutados

```bash
python3.13 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt
python src/test_basic.py
python src/test_cert.py
python src/test_lotes.py
python src/bench.py 5000 --hist-dir=salida/figuras --json=salida/bench.json
python src/bench_cert.py 5000 > salida/bench_cert.txt
python src/escalabilidad.py 5000 --fig-dir=salida/figuras --json=salida/escalabilidad.json
python src/sensibilidad_canal.py --datos=salida/escalabilidad.json --json=salida/sensibilidad_canal.json
jupyter nbconvert --to notebook --execute notebooks/demo_pruebas.ipynb --output-dir=/tmp/nbout
```

No se ha sobrescrito ninguna figura ni dato de `docs/`. Los datos de esta ejecución están en [`docs/datos/comprobacion_nube/`](datos/comprobacion_nube/) (`bench.json`, `bench_cert.txt`, `escalabilidad.json`, `sensibilidad_canal.json`).

## Pruebas funcionales

| Prueba | Resultado | Coincide con `resultados.md` |
|---|---|---|
| `test_basic.py` | 2296 alteraciones de 1 bit por curva, 0 aceptadas; emisor no registrado y curva cruzada rechazados. `TODO OK` | Sí |
| `test_cert.py` | 1016 alteraciones de 1 bit con digest y 2016 con certificado, con y sin caché (6064 en total), 0 aceptadas; AA no confiable y PSID no autorizado rechazados. `TODO OK` | Sí (6064 alteraciones, 0 aceptadas) |
| `test_lotes.py` | Lote válido aceptado, firmas alteradas rechazadas, caso x(R) = r + n aceptado, z_i uniformes. `OK` | Sí |
| Notebook `demo_pruebas.ipynb` | Se ejecuta entero sin errores en 41 s (Brainpool/P-256 al verificar 4,18x, Python/OpenSSL 1,01x) | Sí |

## Tests 2 y 3: firma/verificación y comparación de curvas

`bench.py 5000`, carga útil 200 B, mensaje de 287 B.

| Curva | Operación | Mediana (µs) | p5 | p95 | op/s | `openssl speed` (op/s) | Python ÷ openssl |
|---|---|---:|---:|---:|---:|---:|---:|
| NIST P-256 | firmar | 28,9 | 25,7 | 40,3 | 34 568 | 42 225 | 0,82x |
| NIST P-256 | verificar | 79,1 | 71,3 | 100,0 | 12 635 | 12 944 | 0,98x |
| Brainpool P256r1 | firmar | 310,4 | 278,2 | 411,6 | 3 221 | 3 043 | 1,06x |
| Brainpool P256r1 | verificar | 312,9 | 281,7 | 380,2 | 3 195 | 3 063 | 1,04x |

Comparación (medianas):

| Magnitud | Esta comprobación | Equipo propio | Nube anterior | Diferencia frente al equipo propio |
|---|---:|---:|---:|---:|
| P-256 firmar (µs) | 28,9 | 30,0 | 26,6 | −4 % |
| P-256 verificar (µs) | 79,1 | 74,9 | 75,1 | +6 % |
| Brainpool firmar (µs) | 310,4 | 328,6 | 282,0 | −6 % |
| Brainpool verificar (µs) | 312,9 | 314,2 | 300,0 | 0 % |
| **Brainpool / P-256, firmar** | **10,73x** | 10,95x | 10,61x | −2 % |
| **Brainpool / P-256, verificar** | **3,95x** | 4,19x | 3,99x | −6 % |
| Python ÷ openssl (rango de las 4 operaciones) | 0,82-1,06x | 0,78-0,98x | 0,87-1,19x | dentro de 0,7-1,2 |

Se reproduce lo esperado: Brainpool ~11x más lenta firmando y ~4x verificando, y Python dentro de un ±20 % de `openssl speed`, lejos del orden de magnitud que obligaría a revisar la medición. Como en la nube anterior, en Brainpool Python sale algo más rápido que `openssl speed` (1,04-1,06x): el `openssl` de línea de comandos del sistema es 3.0.13, más antiguo que el OpenSSL 4.0.3 que trae `cryptography`.

## Test 4: certificado completo frente a digest

`bench_cert.py 5000`, carga útil 200 B.

| Operación | Mediana (µs) | p5 | p95 | op/s | Equipo propio (µs) | Nube anterior (µs) |
|---|---:|---:|---:|---:|---:|---:|
| Firmar (digest) | 28,5 | 25,5 | 43,2 | 35 097 | 30,7 | 22,2 |
| Firmar (certificado) | 29,6 | 27,9 | 49,1 | 33 730 | 48,3 | 22,2 |
| Verificar con digest (cert en caché) | 89,1 | 75,1 | 121,7 | 11 228 | 85,8 | 63,1 |
| Verificar con certificado, caché acierta | 91,3 | 79,0 | 129,0 | 10 958 | 81,3 | 63,9 |
| Verificar con certificado, sin caché | 196,5 | 174,4 | 242,6 | 5 089 | 188,6 | 155,2 |
| Verificar con certificado, primer contacto | 201,5 | 184,1 | 254,1 | 4 963 | 194,3 | 156,6 |
| · HashedId8 del certificado | 0,5 | 0,5 | 0,6 | | 0,8 | 0,4 |
| · Validar certificado | 105,5 | 93,9 | 148,2 | | 101,5 | 81,8 |

| Cociente | Esta comprobación | Equipo propio | Nube anterior |
|---|---:|---:|---:|
| **Sin caché / digest** | **2,21x** | 2,20x | 2,46x |
| Caché acierta / digest | 1,02x | 0,95x | 1,01x |
| Firmar con certificado / con digest | 1,04x | 1,57x | 1,00x |

- El cociente que pide el README (certificado sin caché ≈ 2,2 veces digest) se reproduce exactamente: 2,21x.
- Se confirma que la diferencia de firma digest/certificado del equipo propio (30,7 frente a 48,3 µs) era ruido: aquí cuestan lo mismo (28,5 y 29,6 µs).
- Los valores absolutos son ~40 % más lentos que los de la nube anterior del Test 4 (63,1 → 89,1 µs al verificar con digest), pero aquella ejecución se hizo en un Xeon de 2,3 GHz y esta en uno de 2,1 GHz; frente al equipo propio la diferencia es solo del +4 %, y los cocientes se mantienen.
- Tamaños, tiempo en el aire y N canal no dependen de la máquina y son idénticos: 288/413 B, 536/704 µs, 112 vehículos a 10 Hz con digest, 85 con certificado y 109 con la política ETSI. **El límite sigue siendo el canal** en todas las políticas (N CPU a 10 Hz: 1 123 con digest, 509 sin caché).

## Test 5: escalabilidad y verificación por lotes

`escalabilidad.py 5000`.

### 1. Coste por verificación (1 núcleo)

| Caso | Mediana (µs) | p5 | p95 | ver/s | Equipo propio (µs) | Nube anterior (µs) |
|---|---:|---:|---:|---:|---:|---:|
| P-256, digest | 79,0 | 71,2 | 102,7 | 12 662 | 75,1 | 78,8 |
| · parte que no es ECDSA | 2,5 | 2,4 | 4,5 | | 5,2 | 2,5 |
| Brainpool P256r1, digest | 313,1 | 280,0 | 357,6 | 3 194 | 317,4 | 291,2 |
| P-256, certificado sin caché | 194,7 | 172,8 | 272,8 | 5 137 | 183,5 | 192,2 |

Cocientes: Brainpool/P-256 = 3,96x (equipo propio 4,23x, nube anterior 3,70x); sin caché/digest = 2,46x (2,44x y 2,44x). La parte que no es ECDSA es 2,5 µs, como en la nube anterior (en Windows es el doble, 5,2 µs).

### 2. Paralelo (P-256, 2 s por punto, mediana de 3)

| Procesos / hilos | Procesos (ver/s) | Aceleración | Hilos (ver/s) | Aceleración | Nube anterior (proc. / hilos) | Equipo propio (proc. / hilos) |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 12 218 | 1,00x | 12 373 | 1,01x | 1,00x / 1,00x | 1,00x / 1,00x |
| 2 | 24 043 | 1,97x | 22 971 | 1,88x | — | 1,93x / 1,97x |
| 4 | 48 294 | **3,95x** | 39 094 | 3,20x | 4,13x / 2,76x | 3,01x / 3,06x |

Esta máquina escala casi linealmente con procesos hasta sus 4 vCPU (eficiencia 99 %), como la nube anterior. Con 4 procesos la aceleración es mayor que en el equipo propio (3,95x frente a 3,01x), lo que encaja con la explicación de `resultados.md` (en el i7-13700H solo hay 6 P-cores y la frecuencia baja con todos ocupados). Los hilos dan 3,20x con 4 (2,76x en la nube anterior): siguen siendo peores que los procesos, que es la conclusión publicada. Es la diferencia más grande de la comprobación, pero es propia de la máquina y no contradice nada.

### 3. Lotes

| n | 1 | 8 | 16 | 32 | **64** | 128 | 256 | 1024 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S(n), R comprimido | 0,52 | 1,27 | 1,50 | 1,78 | **2,03** | 2,56 | 2,82 | 3,50 |
| S(n), R sin comprimir | 0,55 | 1,42 | 1,73 | 2,09 | 2,45 | 3,28 | 3,72 | 5,01 |
| ver/s 1 núcleo (esta comprobación) | 6 707 | 15 931 | 18 713 | 21 951 | **24 829** | 30 886 | 33 707 | 41 040 |
| ver/s 1 núcleo (equipo propio) | 7 181 | 16 535 | 19 425 | 22 454 | 25 216 | 30 843 | 33 426 | 39 831 |
| ver/s 1 núcleo (nube anterior) | 6 754 | 15 810 | 18 936 | 22 050 | 24 933 | 31 064 | 33 926 | 41 286 |

S(n) es un recuento de operaciones y coincide con `resultados.md` hasta la segunda cifra decimal (las pequeñas variaciones, ±0,01, vienen de las firmas aleatorias del muestreo). Con n = 64 la ganancia de la verificación completa es 1,96x (equipo propio 1,89x, nube anterior 1,96x). El umbral de firmas inválidas también se reproduce: con n = 64 el lote cuesta 0,88x con un 0,5 % de inválidas y 1,23x con un 1 % (resultados.md: deja de compensar con ~0,7 %), y 3,61x con un 10 % (3,6x).

### 4. Número máximo de vehículos

| Escenario | V (ver/s) | f = 1 | f = 10 | f máx. en atasco | Equipo propio, f = 10 | Nube anterior, f = 10 |
|---|---:|---:|---:|---:|---:|---:|
| P-256, 1 núcleo | 12 662 | 12 661 | **1 266** | 12,3 Hz | 1 331 | 1 269 |
| P-256, 4 núcleos (3,95x) | 50 049 | 50 048 | 5 004 | 48,7 Hz | 5 966 (20 hilos) | 5 077 |
| P-256, 1 núcleo + lotes de 64 | 24 829 | 24 829 | 2 482 | 24,1 Hz | 2 521 | — |
| P-256, sin caché | 5 137 | 5 137 | 513 | 5,0 Hz | 544 | — |
| Brainpool, 1 núcleo | 3 194 | 3 194 | **319** | 3,1 Hz | 315 | 343 |
| Canal ITS-G5, CBR 0,6 | | 1 119 | 112 | | 112 | 112 |

Ocupación de un núcleo para verificar lo que entrega el canal con CBR 0,6 (saturado entre paréntesis): P-256 8,8 % (14,7 %), sin caché 21,8 % (36,3 %), Brainpool 35,0 % (58,4 %), lotes 4,5 % (7,5 %). En `resultados.md`: 8,4 % (14,0 %), 20,5 % (34,2 %), 35,5 % (59,2 %) y 4,4 % (7,4 %).

### Sensibilidad del canal

`sensibilidad_canal.py` con los datos de esta ejecución: el canal admite 60-245 vehículos a 10 Hz (112 en el caso base) y en el peor caso (100 B, CBR 1,0) verificar ocupa el **19 % de un núcleo con P-256 y el 77 % con Brainpool** (equipo propio: 18 % y 78 %; nube anterior: 19 % y 71 %). La conclusión «el límite es el canal» se mantiene en las 9 combinaciones.

## Resumen de la comparación

| Cociente o cifra clave | Esperado (README / `resultados.md`) | Esta comprobación | ¿Significativo? |
|---|---|---:|---|
| Brainpool / P-256 al verificar | ≈ 4 (4,19x Test 3, 4,23x Test 5) | 3,95x / 3,96x | No (−6 %) |
| Brainpool / P-256 al firmar | ≈ 11 (10,95x) | 10,73x | No (−2 %) |
| Certificado sin caché / digest | ≈ 2,2 (2,20x) | 2,21x | No |
| Python ÷ openssl | 0,7-1,2 | 0,82-1,06x | No |
| S(64) lotes, R comprimido | 2,03 | 2,03 | No (idéntico) |
| Ganancia de lotes de 64 sobre el total | 1,89x | 1,96x | No (+4 %; menos parseo en Linux) |
| P-256, ver/s en 1 núcleo | 13 316 | 12 662 | No (−5 %) |
| Brainpool, ver/s en 1 núcleo | 3 151 | 3 194 | No (+1 %) |
| N máx. a 10 Hz, P-256 / Brainpool | 1 331 / 315 | 1 266 / 319 | No |
| N canal a 10 Hz (CBR 0,6) | 112 | 112 | No (no depende de la máquina) |
| Aceleración con 4 procesos | 3,01x (equipo propio), 4,13x (nube) | 3,95x | Depende de la máquina, como se explica en `resultados.md` |
| Verificar con digest, Test 4 (nube anterior) | 63,1 µs | 89,1 µs | Diferencia absoluta del +41 %, atribuible a otro procesador (2,3 frente a 2,1 GHz); el cociente sin caché/digest se mantiene |
