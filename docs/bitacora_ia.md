# Bitácora de uso IA
De forma genérica asistencia a la programación. También se usa para la evaluación del progreso del proyecto.
Se trabaja principalmente con Claude Code y Copilot de VS Code.

## Claude Code
Desde el 01/12/2026 se trabaja con Claude Code, donde se configuró un proyecto que tiene acceso al repositorio y en el apartado de configuración tiene el enunciado del proyecto.

Claude Code añade el código en una rama y abre una Pull Request. Como Claude está pendiente de las PR, las correcciones se le piden desde ahí y no desde la aplicación.

## Casos de uso

### Generar el código del commit `primeros pasos`
Fecha: 22/11/2026
Herramienta: Proyecto en Claude Free
Contexto del proyecto: Las normas IEEE 1609.2 y ETSI TS 103 097 y el artículo `Securing vehicle-to-everything (V2X) communication platforms`
Objetivo del proyecto: 
```
El objetivo del proyecto es Cuantificar el coste computacional de la seguridad en V2X y su efecto en la capacidad de un vehículo para procesar los mensajes de su entorno.

Se pide Implementar la firma y verificación ECDSA de un mensaje cooperativo, medir el tiempo por operación y estimar cuántos mensajes por segundo puede verificar el equipo. Con ese dato, calcular el número máximo de vehículos que se pueden atender en una intersección densa si cada uno emite entre 1 y 10 mensajes por segundo. Además, comparar varias curvas (NIST P-256 y Brainpool P256r1), analizar el efecto de incluir el certificado completo o solo su resumen (digest) en cada mensaje y estudiar la verificación por lotes.

Datos y herramientas de partida: Biblioteca cryptography de Python y openssl speed como referencia independiente. Las normas IEEE 1609.2 y ETSI TS 103 097 para el formato de los mensajes seguros. No hace falta un dataset: se generan mensajes sintéticos con el tamaño de un CAM real.
```
Promt: 
```
Primeros pasos: Genera un par de claves, firma un mensaje y verifícalo; comprueba que un mensaje alterado en un solo bit no verifica.
Mide el tiempo con muchas repeticiones (miles) y calcula la mediana, no un solo valor.
Contrasta tu cifra con openssl speed.
Para ello sugiero dividir el código en dos partes, una parte hace de vehículo receptor de mensajes y otra parte que haga de vehículo emisor de mensajes.
```
Se fue iterando en la conversación para arreglar errores con openssl

### Generar en Latex la estructura base de la memoria
Fecha: 30/11/2026
Herramienta: Copilot del VS Code
Nota: Tenía acceso a los archivos del repositorio
Promt inicial: 
``` text
En docs/memoria.tex escribe la estructura base para el documento, quiero que incluya:
- Portada 
- Índice
- Los siguientes apartados: objetivo, método, resultados, validación, conclusiones y limitaciones.
- Referencias
Edita el .gitignore para que al repositorio solo se suba el .tex y el .pdf que genere.
Incluye placeholders si no sabes algo.
```
Después del promt inicial se le pidió ajustar el color de los títulos y los placeholders

### Actualizar `README.md` con instrucciones para la preparación del entorno
Fecha: 30/11/2026
Herramienta: Copilot del VS Code
Nota: Tenía acceso a los archivos del repositorio
Contexto de la conversación: En prompts previos se estaba evaluando el avance del proyecto
Promt utilizado: 
``` text
Escribe en el README las instrucciones para preparar el entorno
```
Verificación (10/12/2026): **parcial**. Se siguió el README en un venv nuevo en un contenedor Linux (Python 3.13.18): `pip install -r requirements.txt` y `pip check` sin errores, las tres pruebas terminan en `OK`, `bench.py`, `bench_cert.py` y `escalabilidad.py` terminan sin error enviando la salida a `salida/`, y el notebook se ejecuta con `jupyter nbconvert --execute`. Los comandos de PowerShell no se probaron porque el contenedor es Linux: **pendiente** repetirlo en Windows en el equipo propio.

### Comparar NIST P-256 y Brainpool P256r1
Fecha: 01/12/2026
Herramienta: Claude Code (Claude Projects), con acceso al repositorio
Tarea: parametrizar la curva en `src/v2x_common.py`, `sender.py` y `receiver.py`; subir la carga útil sintética a 200 B (tamaño CAM); ampliar `src/bench.py` y `src/test_basic.py` a las dos curvas; comparar con `openssl speed ecdsap256 ecdsabrp256r1`; documentar en `docs/resultados.md` (Test 3).
Pendiente de verificar: repetir el benchmark en el equipo propio y revisar las hipótesis sobre el tamaño del CAM.
Revisión (10/12/2026):
- Benchmark en el equipo propio: las cifras están en `docs/resultados.md` (Test 3, commits `ca88565` y `bd0a508`). No se guardó la salida original ni un JSON, así que la única evidencia es esa tabla. **Pendiente de confirmar por el autor** que corresponde a su ejecución; en adelante usar `--json=`.
- Tamaño del CAM: **no resuelto con una fuente**. Ni ETSI TS 103 900 ni TS 103 097 fijan un tamaño (depende de los contenedores opcionales). Los 200 B quedan documentados como hipótesis del trabajo (`docs/referencias_normativas.md`, fila 11), y se recuerda que el tamaño apenas influye en el coste.
### Certificado completo frente a digest (Test 4)
Fecha: 01/12/2026
Herramienta: Claude Code (sesión en la nube con acceso al repositorio)
Tarea: añadir un certificado sintético (~130 B) y el modo digest/certificado al formato de mensaje (`src/certificados.py`), sus pruebas (`src/test_cert.py`), el benchmark de tamaño, coste de parseo+verificación y carga de canal (`src/bench_cert.py`), y documentar resultados e hipótesis en `docs/resultados.md`.
Pendiente de revisar las hipótesis de capa física y de reproducir el benchmark en el equipo propio.
Revisión (10/12/2026):
- Equipo propio: las cifras están en `docs/resultados.md` (Test 4, commit `28e5910`), sin salida original guardada. **Pendiente de confirmar por el autor**, igual que en el Test 3.
- Capa física (ITS-G5 a 6 Mb/s, CBR 0,6): **pendiente**. No se ha localizado la cláusula que respalda cada cifra; queda como hipótesis explícita (`docs/referencias_normativas.md`, fila 12).
- Sí se comprobó la política de certificados de CAM: ETSI TS 103 097 V2.2.1, cl. 7.1.1, pp. 12-13 (digest por defecto, certificado una vez por segundo o ante un AT desconocido).

### Modelo de escalabilidad y verificación por lotes (Test 5)
Fecha: 01/12/2026
Herramienta: Claude Code (sesión en la nube con acceso al repositorio)
Tarea: modelo de escalabilidad (`src/escalabilidad.py`) a partir de las verificaciones/s medidas, para 1-10 mensajes/s por vehículo, con hipótesis explícitas; medida de la verificación en paralelo con procesos e hilos; modelo de verificación por lotes ECDSA con recuento de operaciones en P-256 (`src/lotes_ecc.py`) y sus pruebas (`src/test_lotes.py`); hipótesis de canal movidas a `src/canal.py`; figuras, Test 5 en `docs/resultados.md` y sección 4 de `docs/memoria.tex` con bibliografía.
El 02/12/2026 se repitió `escalabilidad.py` en el equipo propio y se actualizaron Test 5 y la memoria con esas cifras (las de la nube quedan como contraste).
Pendiente de verificar: revisar la bibliografía añadida (páginas de los artículos de congresos sin comprobar).
Revisión (10/12/2026), contrastando con Crossref y researchr/DBLP:
- **Error de la IA**: el artículo de lotes de ECDSA de AFRICACRYPT 2012 se citaba como «A. Das, S. Karati, …». El primer autor es **S. Karati** (Karati, Das, Roy Chowdhury, Bellur, Bhattacharya, Iyer), LNCS 7374, pp. 1-18. Corregido en la memoria, en `resultados.md` y en la leyenda de la figura de lotes.
- Antipa et al.: SAC 2005, LNCS 3897, **pp. 307-318, publicado en 2006** (Crossref, doi 10.1007/11693383_21). Faltaban las páginas.
- Bernstein et al.: CHES 2011, LNCS 6917, **pp. 124-142** (doi 10.1007/978-3-642-23951-9_9). Faltaban las páginas.
- Bellare-Garay-Rabin (pp. 236-250), Pippenger (pp. 230-250) y Hasan et al. (pp. 693-713): **pendientes**, no se volvieron a comprobar.

### Borrador de las secciones de la memoria
Fecha: 02/12/2026
Herramienta: Claude Code (sesión en la nube con acceso al repositorio)
Tarea: redactar en `docs/memoria.tex` un borrador de Objetivo, Método, Resultados (Tests 2-4, con las cifras del equipo propio de `docs/resultados.md`), Validación, Conclusiones y Limitaciones, alinearlo con las cifras del Test 5 en el equipo propio y recompilar `docs/memoria.pdf`.
Pendiente de verificar: completar los datos personales de la portada (marcados en rojo) y revisar la redacción y que las cifras coinciden con `docs/resultados.md`.
Revisión (10/12/2026): la memoria se reescribió (ver la entrada de esa fecha). Portada: por decisión del autor se quitan docente y ciudad y la fecha es la de compilación (`\today`); **nombre y universidad los rellena el autor**. Las cifras de la nueva memoria se tomaron de `docs/resultados.md`.

### Actualización de `README.md`
Fecha: 03/12/2026
Herramienta: Claude Code (sesión en la nube con acceso al repositorio)
Promt: 
```
Actualiza el README para que contenga explicaciones de cómo ejecutar cada prueba y en caso de que se guarden resultados en otra carpeta avisa donde se guarda
```
Corrección: Eliminar la parte en la que explica como generar la memoria desde `docs/memoria.tex`

### Crear el notebook
Fecha: 03/12/2026
Herramienta: Claude Code (sesión en la nube con acceso al repositorio)
Promt: 
```
Crea un notebook en el que se ejecuten todas las pruebas, si es posible el notebook llama a los scripts de la carpeta src. Si tienes que modificar el código de src para poder hacerlo avísame antes de empezar. Guarda el notebook en la carpeta notebooks. Las ejecuciones del notebook se quedan en el notebook, es decir, no se guarda las imágenes ni el .json en la carpeta docs. La idea del notebook es poder hacer una demostración rápida del trabajo. Indica en resultados.md que no se tomaron resultados del notebook y añade en el readme que existe la posibilidad de ejecutar las pruebas desde el notebook
```

### Revisión G3: lotes, normas, memoria y exposición
Fecha: 10/12/2026
Herramienta: Claude Code (sesión en la nube con acceso al repositorio)
Contexto: informe de revisión del 10/12/2026 (guardado en `privada/`).
Prompt:
```
Abre un hilo nuevo para trabajar en estos comentarios de .md adjunto.
```
Errores de la IA detectados (en código generado por Claude Code el 01/12, señalados por el informe de revisión) y correcciones:
- `src/lotes_ecc.py` tomaba los coeficientes como `getrandbits(128) | 1`: solo 2¹²⁷ valores impares, así que la cota declarada de 2⁻¹²⁸ no era correcta (era 2⁻¹²⁷). **Corrección:** z_i uniformes en [1, 2¹²⁸ − 1] y justificación de la cota ≤ 1/(2¹²⁸ − 1) en el código y en `resultados.md`. Evidencia: `test_lotes.py`, prueba 6.
- El modelo descomprimía R a partir de r, pero r = x(R) mod n y x(R) puede ser r + n. Según la descripción de `EcdsaP256Signature` en los módulos ASN.1 de IEEE 1609.2, el punto comprimido de `rSig` lleva la coordenada x de R. **Corrección:** se transmite y usa x(R) (`Firma.xR`) y se comprueba x(R) mod n = r. Evidencia: `test_lotes.py`, prueba 5, con una firma construida con x(R) ≥ n que `cryptography` acepta.
- Bibliografía: orden de autores de Karati et al. (2012) y páginas que faltaban (ver la entrada del Test 5).
Otras tareas: tabla de trazabilidad normativa con cláusula y página (`docs/referencias_normativas.md`), origen de cada cifra en `resultados.md`, matiz de la comparación con OpenSSL, nota sobre la carpeta `data/` y reproducción limpia en el README, memoria reducida de 15 a 5 páginas, guion de la exposición (`docs/exposicion.md`).
Comprobación de la IA: se ejecutaron las tres pruebas y una reproducción en un venv nuevo. Las páginas de IEEE 1609.2 no se pudieron comprobar porque la norma es de pago; se citan las cláusulas que dan los módulos ASN.1 públicos.
