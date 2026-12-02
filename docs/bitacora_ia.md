# Bitácora de uso IA
De forma genérica asistencia a la programación. También se usa para la evaluación del progreso del proyecto.
Se trabaja principalmente con Claude Code y Copilot de VS Code.

## Claude Code
Desde el 01/12/2026 se usa Claude Code, donde se configuró un proyecto que tiene acceso al repositorio y en el apartado de configuración tiene el enunciado del proyecto.

## Casos de uso

### Generar el código del commit `primeros pasos`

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
Pendiente de verificar que las instrucciones son correctas

### Comparar NIST P-256 y Brainpool P256r1
Fecha: 01/12/2026
Herramienta: Claude Code (Claude Projects), con acceso al repositorio
Tarea: parametrizar la curva en `src/v2x_common.py`, `sender.py` y `receiver.py`; subir la carga útil sintética a 200 B (tamaño CAM); ampliar `src/bench.py` y `src/test_basic.py` a las dos curvas; comparar con `openssl speed ecdsap256 ecdsabrp256r1`; documentar en `docs/resultados.md` (Test 3).
Pendiente de verificar: repetir el benchmark en el equipo propio y revisar las hipótesis sobre el tamaño del CAM.
### Certificado completo frente a digest (Test 4)
Fecha: 01/12/2026
Herramienta: Claude Code (sesión en la nube con acceso al repositorio)
Tarea: añadir un certificado sintético (~130 B) y el modo digest/certificado al formato de mensaje (`src/certificados.py`), sus pruebas (`src/test_cert.py`), el benchmark de tamaño, coste de parseo+verificación y carga de canal (`src/bench_cert.py`), y documentar resultados e hipótesis en `docs/resultados.md`.
Pendiente de revisar las hipótesis de capa física y de reproducir el benchmark en el equipo propio.

### Modelo de escalabilidad y verificación por lotes (Test 5)
Fecha: 01/12/2026
Herramienta: Claude Code (sesión en la nube con acceso al repositorio)
Tarea: modelo de escalabilidad (`src/escalabilidad.py`) a partir de las verificaciones/s medidas, para 1-10 mensajes/s por vehículo, con hipótesis explícitas; medida de la verificación en paralelo con procesos e hilos; modelo de verificación por lotes ECDSA con recuento de operaciones en P-256 (`src/lotes_ecc.py`) y sus pruebas (`src/test_lotes.py`); hipótesis de canal movidas a `src/canal.py`; figuras, Test 5 en `docs/resultados.md` y sección 4 de `docs/memoria.tex` con bibliografía.
El 02/12/2026 se repitió `escalabilidad.py` en el equipo propio y se actualizaron Test 5 y la memoria con esas cifras (las de la nube quedan como contraste).
Pendiente de verificar: revisar la bibliografía añadida (páginas de los artículos de congresos sin comprobar).

### Borrador de las secciones de la memoria
Fecha: 02/12/2026
Herramienta: Claude Code (sesión en la nube con acceso al repositorio)
Tarea: redactar en `docs/memoria.tex` un borrador de Objetivo, Método, Resultados (Tests 2-4, con las cifras del equipo propio de `docs/resultados.md`), Validación, Conclusiones y Limitaciones, alinearlo con las cifras del Test 5 en el equipo propio y recompilar `docs/memoria.pdf`.
Pendiente de verificar: completar los datos personales de la portada (marcados en rojo) y revisar la redacción y que las cifras coinciden con `docs/resultados.md`.
