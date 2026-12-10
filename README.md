# G3. Firma y verificación de mensajes V2X (IEEE 1609.2 / ETSI TS 103 097)
Proyecto de la asignatura `Comunicaciones` del Máster en Vehículos Autónomos

## Estructura del repositorio y datos

| Carpeta | Contenido |
|---|---|
| `src/` | Código: emisor, receptor, certificados, benchmarks, modelo de escalabilidad y pruebas |
| `notebooks/` | `demo_pruebas.ipynb`, demostración rápida de todas las pruebas |
| `docs/` | Memoria (`memoria.tex`/`.pdf`), resultados, bitácora de IA, guion de la exposición y trazabilidad normativa |
| `docs/datos/` | Resultados en JSON de `escalabilidad.py` (equipo propio y nube) |
| `docs/figuras/` | Figuras de la memoria |

**No hay carpeta `data/` de entrada ni dataset externo.** El enunciado no lo requiere: los mensajes CAM (carga útil de 200 B), las claves y los certificados son sintéticos y los generan los propios scripts en cada ejecución (`synthetic_cam` en `src/v2x_common.py` y `src/certificados.py`). Los datos *de salida* (resultados medidos) están en `docs/datos/` y en [`docs/resultados.md`](docs/resultados.md), que indica al final qué comando, máquina y fecha produjo cada tabla.

## Preparar el entorno

Se recomienda Python 3.13 (probado con Python 3.13.15) y Git. Desde PowerShell, clona el repositorio y entra en su carpeta:

```powershell
git clone https://github.com/sebascernadasc53/proyecto-comunicaciones-muva.git
Set-Location proyecto-comunicaciones-muva
```

Crea y activa un entorno virtual local e instala las dependencias fijadas en `requirements.txt`:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Comprueba que se está usando el Python del entorno virtual y que sus dependencias están satisfechas:

```powershell
python --version
python -m pip show cryptography
python -m pip check
```

La carpeta `.venv/` está excluida de Git. Si PowerShell no permite activar el entorno, no es necesario cambiar la política de ejecución: ejecuta Python directamente con `.\.venv\Scripts\python.exe` en lugar de `python`.

### Jupyter

`requirements.txt` incluye JupyterLab e `ipykernel`, necesarios para ejecutar el notebook de demostración (`notebooks\demo_pruebas.ipynb`). Con el entorno virtual activado, arráncalo desde la raíz del repositorio:

```powershell
jupyter lab
```

También puede abrirse desde VS Code seleccionando como kernel el Python de `.venv`.

### OpenSSL (para la comparación del benchmark)

`src\bench.py` puede ejecutarse sin OpenSSL; para contrastar sus cifras con `openssl speed`, instala OpenSSL y asegúrate de que `openssl` está en `PATH`, o indica la ruta al ejecutable con `--openssl=RUTA` o con la variable de entorno `OPENSSL_EXE`. El script también lo busca automáticamente en las carpetas de instalación habituales de Windows.

```powershell
openssl version
```

## Cómo ejecutar cada prueba

Todos los comandos se lanzan **desde la raíz del repositorio** (la carpeta `proyecto-comunicaciones-muva`) con el entorno virtual activado. Si no lo has activado, cambia `python` por `.\.venv\Scripts\python.exe`.

### Resumen: qué genera cada script y dónde lo guarda

| Script | Qué hace | Tiempo aprox. | Ficheros que escribe |
|---|---|---|---|
| `src\test_basic.py` | Test 1: firma, verificación y alteración de 1 bit (P-256 y Brainpool) | segundos | Ninguno (solo pantalla) |
| `src\bench.py` | Tests 2 y 3: benchmark de firma/verificación y contraste con `openssl speed` | ~1 min | **`docs\figuras\hist_p256.png`** y **`docs\figuras\hist_bp256.png`** (por defecto); JSON solo con `--json` |
| `src\test_cert.py` | Test 4: mensajes con digest frente a certificado completo | segundos | Ninguno (solo pantalla) |
| `src\bench_cert.py` | Test 4: benchmark de digest frente a certificado y carga de canal | < 1 min | Ninguno (solo pantalla) |
| `src\test_lotes.py` | Test 5: pruebas del modelo de verificación por lotes | segundos | Ninguno (solo pantalla) |
| `src\escalabilidad.py` | Test 5: modelo de escalabilidad, paralelo y lotes | ~1 min | **`docs\figuras\escalabilidad_nmax.png`**, **`escalabilidad_paralelo.png`** y **`escalabilidad_lotes.png`** (por defecto); JSON solo con `--json` |
| `docs\memoria.tex` | Memoria en LaTeX | segundos | **`docs\memoria.pdf`** |

Los módulos `src\sender.py`, `src\receiver.py`, `src\v2x_common.py`, `src\certificados.py`, `src\canal.py` y `src\lotes_ecc.py` no se ejecutan directamente: los importan los scripts anteriores.

> **Aviso:** con las opciones por defecto, `bench.py` y `escalabilidad.py` **sobrescriben las figuras de `docs\figuras\`**, que son las que usa la memoria. Para hacer pruebas sin tocarlas, usa `--no-hist` / `--no-plots`, o envíalas a otra carpeta con `--hist-dir=` / `--fig-dir=` (la carpeta se crea si no existe). Del mismo modo, `--json=docs\datos\escalabilidad.json` reemplaza los datos guardados en el repositorio.

Los resultados obtenidos y su análisis están en [`docs/resultados.md`](docs/resultados.md).

### Demostración rápida desde el notebook

También se pueden ejecutar todas las pruebas desde el notebook [`notebooks/demo_pruebas.ipynb`](notebooks/demo_pruebas.ipynb), pensado para una demostración rápida del trabajo. Con JupyterLab instalado (ver [Jupyter](#jupyter)):

```powershell
jupyter lab notebooks\demo_pruebas.ipynb
```

y después *Run > Run All Cells*. El notebook llama a los scripts de `src\` uno tras otro (Test 1 a Test 5) con el mismo Python del entorno virtual y muestra su salida en cada celda; tarda alrededor de un minuto. Para que sea ágil usa menos repeticiones que las ejecuciones de la memoria (`bench.py` y `bench_cert.py` con 2000 repeticiones, `openssl speed` con 1 s por prueba y `escalabilidad.py --quick`).

El notebook **no escribe nada en `docs\`**: las figuras se generan en una carpeta temporal, se muestran incrustadas en el propio notebook y la carpeta se borra al terminar; no se guarda ningún JSON. Los resultados de [`docs/resultados.md`](docs/resultados.md) no proceden del notebook.

### Test 1: firmar, verificar y alterar un bit

```powershell
python src\test_basic.py
```

Para cada curva (NIST P-256 y Brainpool P256r1) firma un CAM sintético, comprueba que verifica, invierte uno a uno todos los bits del mensaje (ninguno debe verificar), y comprueba que se rechazan un emisor desconocido y un mensaje firmado con la otra curva. Termina con `TODO OK`; si algo falla, se detiene con un `AssertionError`. No guarda ficheros.

### Tests 2 y 3: benchmark de firma/verificación y comparación de curvas

```powershell
python src\bench.py 5000
```

El número es la cantidad de repeticiones por operación (por defecto 5000, tras 200 de calentamiento); se informa la mediana, p5 y p95, las operaciones por segundo y, si encuentra OpenSSL, el cociente frente a `openssl speed`. Por defecto mide las dos curvas con una carga útil sintética de 200 B.

**Dónde se guardan los resultados:**
- Histogramas de tiempos, uno por curva: **`docs\figuras\hist_p256.png`** y **`docs\figuras\hist_bp256.png`** (sobrescribe los existentes). La ruta exacta se imprime al terminar cada curva.
- JSON con las cifras: solo si se pasa `--json=FICHERO`; la ruta es relativa a la carpeta desde la que ejecutas el comando (la carpeta debe existir).

Opciones:

```powershell
python src\bench.py 5000 --curve=p256                 # solo una curva (p256 | bp256 | all)
python src\bench.py 5000 --payload=300                # otro tamaño de carga útil, en bytes
python src\bench.py 5000 --seconds=5                  # duración de cada prueba de openssl speed (por defecto 3 s)
python src\bench.py 5000 --no-openssl                 # sin la referencia de openssl speed
python src\bench.py 5000 --openssl="C:\Program Files\OpenSSL-Win64\bin\openssl.exe"
python src\bench.py 5000 --json=resultados.json       # guarda las cifras en .\resultados.json
python src\bench.py 5000 --hist-dir=salida\figuras    # histogramas en .\salida\figuras\ en lugar de docs\figuras\
python src\bench.py 5000 --no-hist                    # sin histogramas (no escribe nada en docs\figuras\)
```

Si el cociente Python/OpenSSL difiere en más de un orden de magnitud, el script imprime un aviso para revisar la medición.

### Test 4: certificado completo frente a digest

Pruebas funcionales (no guardan ficheros):

```powershell
python src\test_cert.py
```

Comprueba que un digest de un emisor desconocido se rechaza, que el certificado completo de una AA de confianza se acepta y queda en caché, que alterar cualquier bit invalida el mensaje en ambos modos y que se rechazan una AA no confiable y un PSID no autorizado. Termina con `TODO OK`.

Benchmark (solo imprime en pantalla, no guarda ficheros):

```powershell
python src\bench_cert.py 5000
python src\bench_cert.py 5000 --payload=300   # otro tamaño de carga útil (por defecto 200 B)
```

Mide tamaño del mensaje, coste de firma y de verificación (con y sin caché del certificado) y estima la carga de canal (CBR) y el número máximo de vehículos por canal y por CPU a 1 y 10 mensajes/s. Si quieres conservar la salida, redirígela a un fichero, por ejemplo `python src\bench_cert.py 5000 > bench_cert.txt`.

### Test 5: modelo de escalabilidad y verificación por lotes

Pruebas del modelo de lotes (no guardan ficheros):

```powershell
python src\test_lotes.py
```

Comprueba que el modelo de verificación individual coincide con `cryptography`, que un lote válido se acepta y que cualquier firma alterada lo invalida. Termina con `OK`.

Modelo de escalabilidad (`src\escalabilidad.py`): mide el coste por verificación en un núcleo, el rendimiento con varios procesos e hilos, modela la verificación por lotes (que `cryptography` no ofrece) y calcula el número máximo de vehículos para 1-10 mensajes/s, con las hipótesis impresas al principio de la salida. Tarda alrededor de un minuto; cierra otros programas pesados mientras se ejecuta, porque la medición en paralelo usa todos los núcleos.

```powershell
python src\escalabilidad.py 5000 --json=docs\datos\escalabilidad.json   # ejecución completa (la usada en la memoria)
python src\escalabilidad.py --quick                                     # prueba rápida (N=500, 0,5 s, lotes hasta 64)
python src\escalabilidad.py 5000 --workers=8 --rho=0.5                  # hasta 8 procesos; 50 % de CPU para seguridad
python src\escalabilidad.py 5000 --seconds=3 --batch-max=256            # duración de cada medida en paralelo; mayor lote
python src\escalabilidad.py --quick --fig-dir=salida\figuras            # figuras en .\salida\figuras\
python src\escalabilidad.py --quick --no-plots                          # sin figuras
```

**Dónde se guardan los resultados:**
- Figuras: **`docs\figuras\escalabilidad_nmax.png`**, **`docs\figuras\escalabilidad_paralelo.png`** y **`docs\figuras\escalabilidad_lotes.png`** (sobrescribe las existentes), o en la carpeta de `--fig-dir=`. Las rutas se imprimen al final.
- JSON con todos los datos: solo con `--json=FICHERO`, relativo a la carpeta desde la que ejecutas. En el repositorio, `docs\datos\escalabilidad.json` contiene la ejecución del equipo propio y `docs\datos\escalabilidad_nube.json` la del contenedor en la nube usada como contraste.


## Reproducción limpia

Para comprobar que el repositorio se reproduce solo con este README, desde una copia recién clonada:

1. Crear un venv nuevo e instalar `requirements.txt` (sección [Preparar el entorno](#preparar-el-entorno)) y ejecutar `python -m pip check`.
2. Lanzar las tres pruebas: `test_basic.py`, `test_cert.py` y `test_lotes.py`. Cada una termina con `TODO OK` u `OK`.
3. Lanzar los benchmarks **sin sobrescribir** los resultados del repositorio, enviando figuras y JSON a otra carpeta:

```powershell
New-Item -ItemType Directory -Force salida | Out-Null
python src\bench.py 5000 --hist-dir=salida\figuras --json=salida\bench.json
python src\bench_cert.py 5000 > salida\bench_cert.txt
python src\escalabilidad.py 5000 --fig-dir=salida\figuras --json=salida\escalabilidad.json
```

4. Opcional: abrir el notebook y ejecutar *Run All Cells*.

Las cifras absolutas dependen de la máquina; lo que debe reproducirse son los órdenes de magnitud y los cocientes (Brainpool/P-256 ≈ 4 al verificar, certificado sin caché ≈ 2,2 veces el coste con digest, cociente Python/OpenSSL entre 0,7 y 1,2).

## Referencias
* M. Hasan, S. Mohan, T. Shimizu y H. Lu, «Securing vehicle-to-everything (V2X) communication platforms», IEEE Transactions on Intelligent Vehicles, 5(4), pp. 693–713, 2020. https://doi.org/10.1109/TIV.2020.2987430
* "IEEE Standard for Wireless Access in Vehicular Environments--Security Services for Application and Management Messages," in IEEE Std 1609.2-2022 (Revision of IEEE Std 1609.2-2016) , vol., no., pp.1-349, 20 March 2023, doi: 10.1109/IEEESTD.2023.10075082. 
* [ETSI TS 103 097 V2.2.1 (2026-03)](https://www.etsi.org/deliver/etsi_ts/103000_103099/103097/02.02.01_60/ts_103097v020201p.pdf)
