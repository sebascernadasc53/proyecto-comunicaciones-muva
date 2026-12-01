# proyecto-comunicaciones-muva
Repositorio relativo al proyecto de la asignatura "Comunicaciones" del Máster en Vehículos Autónomos
# G3. Firma y verificación de mensajes V2X (IEEE 1609.2 / ETSI TS 103 097)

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

### Jupyter (opcional)

No hay dependencias de Jupyter en `requirements.txt`; para trabajar con notebooks, instala JupyterLab dentro del entorno virtual activado y arráncalo desde la raíz del repositorio:

```powershell
python -m pip install jupyterlab
jupyter lab
```

### OpenSSL (para la comparación del benchmark)

El benchmark de Python puede ejecutarse sin OpenSSL; para comparar resultados, instala OpenSSL y asegúrate de que `openssl` está en `PATH`, o indica la ruta al ejecutable:

```powershell
openssl version
python src\bench.py 5000
python src\bench.py 5000 --openssl="C:\Program Files\OpenSSL-Win64\bin\openssl.exe"
```

El benchmark busca OpenSSL automáticamente y admite también la variable de entorno `OPENSSL_EXE`.

Por defecto se miden las dos curvas admitidas por IEEE 1609.2 / ETSI TS 103 097 (NIST P-256 y Brainpool P256r1) con una carga útil sintética de 200 B. Opciones:

```powershell
python src\bench.py 5000 --curve=p256          # solo una curva (p256 | bp256 | all)
python src\bench.py 5000 --payload=300         # otro tamaño de carga útil, en bytes
python src\bench.py 5000 --no-openssl          # sin la referencia de openssl speed
python src\bench.py 5000 --json=resultados.json # guarda las cifras en JSON
python src\bench.py 5000 --no-hist             # sin histogramas (por defecto se guardan en docs\figuras\)
```

### Modelo de escalabilidad y verificación por lotes

`src/escalabilidad.py` mide el coste por verificación en un núcleo, el rendimiento con varios procesos e hilos, modela la verificación por lotes (que `cryptography` no ofrece) y calcula el número máximo de vehículos para 1-10 mensajes/s, con las hipótesis impresas al principio de la salida. Tarda alrededor de un minuto:

```powershell
python src\test_lotes.py                                     # pruebas del modelo de lotes
python src\escalabilidad.py 5000 --json=docs\datos\escalabilidad.json
python src\escalabilidad.py --quick                           # prueba rápida
python src\escalabilidad.py 5000 --workers=8 --rho=0.5        # hasta 8 procesos; 50 % de CPU para seguridad
```

Las figuras se guardan en `docs\figuras\escalabilidad_*.png`. Cierra otros programas pesados mientras se ejecuta: la medición en paralelo usa todos los núcleos.

## Referencias
* M. Hasan, S. Mohan, T. Shimizu y H. Lu, «Securing vehicle-to-everything (V2X) communication platforms», IEEE Transactions on Intelligent Vehicles, 5(4), pp. 693–713, 2020. https://doi.org/10.1109/TIV.2020.2987430
* "IEEE Standard for Wireless Access in Vehicular Environments--Security Services for Application and Management Messages," in IEEE Std 1609.2-2022 (Revision of IEEE Std 1609.2-2016) , vol., no., pp.1-349, 20 March 2023, doi: 10.1109/IEEESTD.2023.10075082. 
* [ETSI TS 103 097 V2.2.1 (2026-03)](https://www.etsi.org/deliver/etsi_ts/103000_103099/103097/02.02.01_60/ts_103097v020201p.pdf)