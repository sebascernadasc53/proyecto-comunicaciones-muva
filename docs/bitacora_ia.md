# Bitácora de uso IA
Para la elaboración de este trabajo se usó IA. En este documento se detallan los principales casos de uso. 

El trabajo hecho por la IA fue verificado.

Se trabaja principalmente con Claude Code y GitHub Copilot en VS Code (Plan gratuito).

Notas: 
1. Algunas de las entradas de la bitácora fueron escritas por el propio Claude.
2. Cualquier cifra de resultados en este documento puede corresponder a resultados antiguos, para consultar resultados véase [`docs/resultados.md`](resultados.md).
3. Las entradas están por orden cronológico, algunas tienen comentarios adicionales de revisiones posteriores.

## Claude Code
Desde el 01/12/2026 se trabaja con Claude Code, donde se configuró un proyecto que tiene acceso al repositorio y en el apartado de configuración tiene como objetivo del proyecto el enunciado del mismo.

Claude Code añade el código en una rama y abre una Pull Request. Como Claude está pendiente de las PR, las correcciones se le piden desde ahí y no desde la aplicación. Las PR que tienen comentarios con correcciones o cambios adicionales son: PR2, PR3, PR4, PR5, PR7, PR8, PR10, PR12

Se puede trazar el uso de Claude Code en los commits hechos por Claude

En todo momento se usó el modelo Opus 5.5 con esfuerzo en medio

## Casos de uso

### Generar el código del commit `primeros pasos`
Fecha: 22/11/2026

Herramienta: Proyecto en Claude Free

Modelo: Sonnet 5.5 - Esfuerzo Medio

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

Revisión (13/12/2026): las pruebas del 12/12 se ejecutaron en Windows 11 en el equipo propio (Python 3.13.15, ver `docs/resultados/bench.json`). **Pendiente** que el autor verifique en Windows la preparación del entorno (venv, activación en PowerShell, `pip install`) y algunas de las ejecuciones alternativas que describe el README.

Revisión (13/12/2026, en el PR #12): el autor comprobó en Windows que todos los comandos del README funcionan. **Resuelto.** En el mismo PR se pidió reorganizar el README:
```
En el README modificar la explicación de la ejecución de las pruebas. En el apartado `Cómo ejecutar cada prueba` se muestran todos los comandos para ejecutar las pruebas exactas del estudio. A continuación, en un apartado nuevo llamado `Otras ejecuciones`, se explican las variantes. De paso añadir un índice al README.
```
Resultado: «Cómo ejecutar cada prueba» tiene solo los comandos de la tabla «Origen de cada cifra» de `docs/resultados.md` (con `--json=` y la redirección a `docs\resultados\`), «Otras ejecuciones» reúne el notebook y las variantes de cada script, y se añadió un índice al principio.

### Comparar NIST P-256 y Brainpool P256r1
Fecha: 01/12/2026

Herramienta: Claude Code (Claude Projects), con acceso al repositorio

Tarea: parametrizar la curva en `src/v2x_common.py`, `sender.py` y `receiver.py`; subir la carga útil sintética a 200 B (tamaño CAM); ampliar `src/bench.py` y `src/test_basic.py` a las dos curvas; comparar con `openssl speed ecdsap256 ecdsabrp256r1`; documentar en `docs/resultados.md` (Test 3).
Pendiente de verificar: repetir el benchmark en el equipo propio y revisar las hipótesis sobre el tamaño del CAM.

Revisión (10/12/2026):
- Benchmark en el equipo propio: las cifras están en `docs/resultados.md` (Test 3, commits `ca88565` y `bd0a508`). No se guardó la salida original ni un JSON, así que la única evidencia es esa tabla. **Pendiente de confirmar por el autor** que corresponde a su ejecución; en adelante usar `--json=`.
- Tamaño del CAM: **no resuelto con una fuente**. Ni ETSI TS 103 900 ni TS 103 097 fijan un tamaño (depende de los contenedores opcionales). Los 200 B quedan documentados como hipótesis del trabajo (`docs/referencias_normativas.md`, fila 11), y se recuerda que el tamaño apenas influye en el coste.

Revisión (13/12/2026), **resuelto**:
- Equipo propio: la ejecución completa del 12/12 en el portátil (Windows 11, modo «Equilibrado») quedó guardada en `docs/resultados/bench.json`, y la tabla del Test 3 en `resultados.md` y en la memoria coincide con ese fichero.
- Tamaño del CAM: `docs/referencias_normativas.md`, fila 11, pasa a «Hipótesis contrastada» frente a 3GPP TR 37.885 V15.3.0, cl. 6.1.5 (190-300 B), y `src/sensibilidad_canal.py` prueba 100, 200 y 300 B.

### Certificado completo frente a digest (Test 4)
Fecha: 01/12/2026

Herramienta: Claude Code (sesión en la nube con acceso al repositorio)

Tarea: añadir un certificado sintético (~130 B) y el modo digest/certificado al formato de mensaje (`src/certificados.py`), sus pruebas (`src/test_cert.py`), el benchmark de tamaño, coste de parseo+verificación y carga de canal (`src/bench_cert.py`), y documentar resultados e hipótesis en `docs/resultados.md`.

Pendiente de revisar las hipótesis de capa física y de reproducir el benchmark en el equipo propio.

Revisión (10/12/2026):
- Equipo propio: las cifras están en `docs/resultados.md` (Test 4, commit `28e5910`), sin salida original guardada. **Pendiente de confirmar por el autor**, igual que en el Test 3.
- Capa física (ITS-G5 a 6 Mb/s, CBR 0,6): **pendiente**. No se ha localizado la cláusula que respalda cada cifra; queda como hipótesis explícita (`docs/referencias_normativas.md`, fila 12).
- Sí se comprobó la política de certificados de CAM: ETSI TS 103 097 V2.2.1, cl. 7.1.1, pp. 12-13 (digest por defecto, certificado una vez por segundo o ante un AT desconocido).

Revisión (13/12/2026), **resuelto**:
- Equipo propio: salida de la ejecución del 12/12 guardada en `docs/resultados/bench_cert.txt` (contraste de la nube en `bench_cert_nube.txt`).
- Capa física: `docs/referencias_normativas.md`, fila 12, comprobada con ETSI EN 302 663 (V1.3.1 y V1.2.1) y ETSI TS 102 687 V1.2.1, con cláusula y página.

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

Revisión (13/12/2026): el autor comprobó las páginas de Bellare-Garay-Rabin (pp. 236-250), Pippenger (pp. 230-250) y Hasan et al. (pp. 693-713) y son correctas. **Resuelto.**

### Borrador de las secciones de la memoria
Fecha: 02/12/2026

Herramienta: Claude Code (sesión en la nube con acceso al repositorio)

Tarea: redactar en `docs/memoria.tex` un borrador de Objetivo, Método, Resultados (Tests 2-4, con las cifras del equipo propio de `docs/resultados.md`), Validación, Conclusiones y Limitaciones, alinearlo con las cifras del Test 5 en el equipo propio y recompilar `docs/memoria.pdf`.

Pendiente de verificar: completar los datos personales de la portada (marcados en rojo) y revisar la redacción y que las cifras coinciden con `docs/resultados.md`.

Revisión (10/12/2026): la memoria se reescribió (ver la entrada de esa fecha). Portada: por decisión del autor se quitan docente y ciudad y la fecha es la de compilación (`\today`); **nombre y universidad los rellena el autor**. Las cifras de la nueva memoria se tomaron de `docs/resultados.md`.

Revisión (13/12/2026): se compararon las cifras principales de la memoria con `docs/resultados.md` (112 vehículos y 1 119 mensajes/s por canal, 85 con certificado, 18 797 verificaciones/s, aceleración de 1,92x con lotes, 6,0 % de CPU) y coinciden; el PDF tiene 6 páginas. La cita de IEEE 1609.2 en la bibliografía se actualizó para indicar que también se contrastó con el PDF de la edición 2022. **Pendiente**: solo los datos de la portada (`\autores`, `\institucion`), que rellena el autor.

Revisión (14/12/2026): Datos de la portada incluídos. **Resuelto**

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
#### Infome
Fecha: 02/12/2026

Herramienta: Copilot VS Code (con acceso al repositorio y carpeta `privada`)

Promt 1: 
```
Revisa todo el repositorio y compara lo que hay con las instrucciones que te paso. Escribe un reporte de lo que falta, lo que hay que corregir, lo que se puede mejorar y cualquier otro comentario que consideres necesario. Guarda el reporte en la carpeta privada. Ten en cuenta que falta hacerle merge de una rama al main, considera el contenido de esa rama. No modifiques nada de lo que se sube al repositorio.

Instrucciones genéricas:
1. Define el alcance en una página. Escribe la pregunta que vas a responder, los datos que usarás, las métricas que calcularás y el entregable. 
2. Prepara el entorno. Prepara un entorno de trabajo (pPy) (venv o conda), Jupyter y git. Crea un repositorio en GitHub con README.md, requirements.txt y las carpetas data/, src/, notebooks/ y docs/. Comparte el repositorio con el profesor (Usuario ecomesana).
El repositorio GitHub debe reflejar el trabajo desde el primer día, con commits frecuentes y mensajes claros.
3. Lee antes de programar. Dedica las primeras horas a la fuente primaria (especificación, norma o documentación del dataset) y anota cinco preguntas que tu análisis debe contestar.
4. Consigue un primer resultado pronto. Durante la primera semana debes tener un pipeline mínimo: cargar un dato, calcular una métrica y mostrar un gráfico, aunque sea tosco.
5. Usa la IA con método. Dale el contexto completo (objetivo, formato de los datos, restricciones), pide el código por pasos, ejecútalo y compruébalo. No aceptes ninguna cifra, campo de un estándar o referencia sin contrastarla con una fuente.
6. Verifica de forma sistemática. Escribe casos de prueba pequeños con resultado conocido, compara con una herramienta de referencia o un valor publicado y revisa los órdenes de magnitud y las unidades.
7. Reserva el tiempo para el análisis crítico, la memoria y la exposición.
Qué se entrega
Repositorio con el código, instrucciones para reproducir los resultados y una muestra de los datos o la forma de obtenerlos.
Memoria de 4–6 páginas con objetivo, método, resultados, validación, conclusiones y limitaciones.
Bitácora de uso de IA: prompts relevantes, errores detectados en las respuestas y cómo se corrigieron.
Exposición de 5 minutos más 5 de preguntas


Instrucciones especificas:
G3. Firma y verificación de mensajes V2X (IEEE 1609.2 / ETSI TS 103 097)
Objetivo. Cuantificar el coste computacional de la seguridad en V2X y su efecto en la capacidad de un vehículo para procesar los mensajes de su entorno.
Qué se pide. Implementar la firma y verificación ECDSA de un mensaje cooperativo, medir el tiempo por operación y estimar cuántos mensajes por segundo puede verificar el equipo. Con ese dato, calcular el número máximo de vehículos que se pueden atender en una intersección densa si cada uno emite entre 1 y 10 mensajes por segundo. Además, comparar varias curvas (NIST P-256 y Brainpool P256r1), analizar el efecto de incluir el certificado completo o solo su resumen (digest) en cada mensaje y estudiar la verificación por lotes.
Datos y herramientas de partida. Biblioteca cryptography de Python y openssl speed como referencia independiente. Las normas IEEE 1609.2 y ETSI TS 103 097 para el formato de los mensajes seguros. No hace falta un dataset: se generan mensajes sintéticos con el tamaño de un CAM real.
Primeros pasos.
Genera un par de claves, firma un mensaje y verifícalo; comprueba que un mensaje alterado en un solo bit no verifica.
Mide el tiempo con muchas repeticiones (miles) y calcula la mediana, no un solo valor.
Contrasta tu cifra con openssl speed; si difieren en un orden de magnitud, revisa tu medición.
Entregable. Código, benchmark reproducible y modelo de escalabilidad con las hipótesis claramente indicadas.
```
A fecha 10/12/2026 se pidió otro informe en el mismo chat, promt:
```
Escribe un informe nuevo. ecomesana tiene acceso al repositorio
```

#### Revisión
Fecha: 10/12/2026

Herramienta: Claude Code (sesión en la nube con acceso al repositorio) 

Contexto: informe de revisión del 10/12/2026 (guardado en `privada/`).

Prompt:
```
Abre un hilo nuevo para trabajar en estos comentarios de .md adjunto.
```
Nota: `.md adjunto` hace referencia al informe generado por Copilot.


Errores de la IA detectados (en código generado por Claude Code el 01/12, señalados por el informe de revisión) y correcciones:
- `src/lotes_ecc.py` tomaba los coeficientes como `getrandbits(128) | 1`: solo 2¹²⁷ valores impares, así que la cota declarada de 2⁻¹²⁸ no era correcta (era 2⁻¹²⁷). **Corrección:** z_i uniformes en [1, 2¹²⁸ − 1] y justificación de la cota ≤ 1/(2¹²⁸ − 1) en el código y en `resultados.md`. Evidencia: `test_lotes.py`, prueba 6.
- El modelo descomprimía R a partir de r, pero r = x(R) mod n y x(R) puede ser r + n. Según la descripción de `EcdsaP256Signature` en los módulos ASN.1 de IEEE 1609.2, el punto comprimido de `rSig` lleva la coordenada x de R. **Corrección:** se transmite y usa x(R) (`Firma.xR`) y se comprueba x(R) mod n = r. Evidencia: `test_lotes.py`, prueba 5, con una firma construida con x(R) ≥ n que `cryptography` acepta.
- Bibliografía: orden de autores de Karati et al. (2012) y páginas que faltaban (ver la entrada del Test 5).
Otras tareas: tabla de trazabilidad normativa con cláusula y página (`docs/referencias_normativas.md`), origen de cada cifra en `resultados.md`, matiz de la comparación con OpenSSL, nota sobre la carpeta `data/` y reproducción limpia en el README, memoria reducida de 15 a 5 páginas, guion de la exposición (`docs/exposicion.md`).
Comprobación de la IA: se ejecutaron las tres pruebas y una reproducción en un venv nuevo. Las páginas de IEEE 1609.2 no se pudieron comprobar porque la norma es de pago; se citan las cláusulas que dan los módulos ASN.1 públicos.
Cambios pedidos después en la PR (10/12/2026):
```
Memoria: añadir un glosario de siglas y acrónimos; añadir un formulario explicando las fórmulas que se usan; no superar en el conjunto las 6 páginas.
README y carpeta data/: en vez de explicar por qué no hay una carpeta data/, incluir en la carpeta un pequeño documento explicando cómo se generan los mensajes CAM, las claves y los certificados sintéticos.
```
Resultado: glosario y formulario al final de la memoria (6 páginas en total) y `data/README.md`. El comando de ejemplo de `data/README.md` se ejecutó y da 131 B de certificado y 413 B de mensaje, como indica el texto.

#### Revisión G3: sensibilidad del canal
Fecha: 12/12/2026

Herramienta: Claude Code (sesión en la nube con acceso al repositorio)

Contexto: revisión G3 (versión 9ae7eae), punto «Hipótesis del canal»: el número de vehículos por canal depende del CBR de referencia y de la carga útil supuesta (200 B).

Prompt:
```
Inicia un nuevo hilo para esto: Revisa estos comentarios: [texto de la revisión G3]
```
Después: «No abras un PR», «Y tampoco modifiques el repo» (el trabajo se dejó en la carpeta del proyecto) y, una vez fusionado el PR #8, «Ahora puedes modificar el repositorio, abre una PR con los cambios».

Resultado: `src/sensibilidad_canal.py` (sin medidas nuevas: reutiliza `docs/resultados/escalabilidad.json` y `canal.py`), `docs/resultados/sensibilidad_canal.json`, sección en `resultados.md`, párrafo y tabla en la memoria (sigue en 6 páginas) y fila en el README. Con CAM de 100-300 B y CBR 0,4-1,0 el canal admite 60-245 vehículos a 10 Hz y, en el peor caso, verificar ocupa el 18 % de un núcleo con P-256 y el 78 % con Brainpool.
Comprobación de la IA: el caso base reproduce las cifras ya publicadas (1 119 mensajes/s, 112 vehículos, 8,4 % y 35,5 %); se ejecutó también con los datos de la nube; la memoria se compiló con pdflatex y tiene 6 páginas.
Pendiente: los datos de portada (`\autores`, `\institucion`) siguen marcados en rojo.

### Revisión de resultados

Fecha: 12/12/2026

#### Resultados nube
Promt:
```
Inicia un nuevo hilo para esto: Quiero que ejecutes todas las pruebas de nuevo para hacer una comprobación de los resultados. Crea en la carpeta docs un archivo llamado `resultados_nube.md` y compáralos con los que existen en `resultados.md` si existe una diferencia significativa, avisa. Esta vez trabaja en la rama `comprobacion-resultados`
```

Resultado:
Ver: [`resultados_nube.md`](https://github.com/sebascernadasc53/proyecto-comunicaciones-muva/blob/98186cf/docs/resultados_nube.md) (versión de ese momento; después se fusionó en `resultados.md`)

#### Resultados equipo propio

Promt:
```
Ejecuté las pruebas en mi equipo, puse los resultados en `resultados_pc.md` revísalos, las imágenes que hay en el repositorio en la rama `comprobacion-resultados` son los de la ejecución que acabo de hacer, revisa que hice todas las pruebas y los hallazgos de la comparación
```
Problemas encontrados:
- Claude avisa que faltaba una prueba
- Detecta un error de explicación en [`resultados_pc.md`](https://github.com/sebascernadasc53/proyecto-comunicaciones-muva/blob/98186cf/docs/resultados_pc.md) (versión de ese momento; después se fusionó en `resultados.md`)
- Se encontraron diferencias significativas en los resultados.

A raiz de lo último se inició una conversación para descubrir la causa de la diferencia:
1. Claude dice: "Lo más probable es que la ejecución anterior estuviera en modo de ahorro de energía o con carga de fondo;"
2. Sugiero que puede ser la diferencia de las aplicaciones abiertas en cada momento
3. Se comprueba abriendo aplicaciones y ejecutando un benchmark reducido. Se descarta ese motivo
4. Reviso el modo de energía y compruebo que está en `equilibrado` la otra vez estaba en `ahorro de energía`. Hago la comprobación ejecutando un benchmark reducido. Se comprueba que ese era el motivo de la diferencia

Los cambios y conclusiones quedaron registrados en estos commits:
- [`82b2c88`](https://github.com/sebascernadasc53/proyecto-comunicaciones-muva/commit/82b2c883cb161c511b0b62a332fdbaabd179eaa4)
- [`2d8e33b`](https://github.com/sebascernadasc53/proyecto-comunicaciones-muva/commit/2d8e33bc313d9043e573be53cbaea043c5a21fe8)
- [`0bfa659`](https://github.com/sebascernadasc53/proyecto-comunicaciones-muva/commit/0bfa659b025369027d7f4d9dd18ff20e13c76ba1)
- [`347dda7`](https://github.com/sebascernadasc53/proyecto-comunicaciones-muva/commit/347dda7aa39cc7209ab4ebbe60cbbfb61064c9ff)
- [`b204c3e`](https://github.com/sebascernadasc53/proyecto-comunicaciones-muva/commit/b204c3eae5a7e0e4737a1e3b8a020d5992c4d161)

### Generar imagen de la portada
Fecha: 13/12/2026

Herramienta: Nano Banana 3

Promt:
```
Una imagen para la portada de un trabajo titulado "Firma y verificación de mensajes V2X (IEEE 1609.2 / ETSI TS 103 097)"
```

Problema detectado: generaba un libro con ese título y la imagen

Promts de corrección:
```
Dame la imagen que está en la portada, sin el título y otros textos. No modifiques la imagen
```
y
```
La imagen sóla, no en un libro
```

### Otros usos
Además de los usos detallados anteriormente se usó la IA para:
1. revisar el avance del proyecto generando informes de uso interno
2. generar explicaciones del trabajo
3. hacer las diapositivas de la presentación
4. implementaciones descartadas
5. otros textos para uso propio

## Conclusión y comentario personal
Usar la IA en este trabajo fue de extrema utilidad dado que mis conocimientos previos del tema eran nulos y mis habilidades en python no son suficientes para elaborar un trabajo como este en tan poco tiempo.
Este trabajo es el primero que hago usando agentes de IA por lo que fui aprendiendo a cómo trabajar con ellos sobre la marcha. Por ello, la IA hacía cosas sin que se las pidiese, por ejemplo, incluír entradas en la bítacora.