# Guion de la exposición (5 min + 5 min de preguntas)

Unas 650-700 palabras habladas caben en 5 minutos. Cada bloque indica el tiempo, qué mostrar y la idea que tiene que quedar. Conviene ensayarlo en voz alta con cronómetro al menos dos veces.

## 1. Problema y pregunta (0:00-0:40)
**Mostrar:** título y una frase con la pregunta.
- Cada vehículo emite de 1 a 10 CAM por segundo (TS 103 900, cl. 6.1.2) y cada uno va firmado con ECDSA (TS 103 097 / IEEE 1609.2).
- El receptor verifica todos los que oye. **Pregunta: ¿cuánto cuesta esa verificación y cuántos vehículos puede atender un receptor en una intersección densa?**

## 2. Método (0:40-1:30)
**Mostrar:** esquema emisor → mensaje (cabecera | 200 B | HashedId8 o certificado | r‖s) → receptor.
- Python + `cryptography`, NIST P-256 y Brainpool P256r1, mensajes sintéticos de tamaño CAM.
- 5 000 repeticiones tras calentamiento, **mediana** y p5/p95; contraste con `openssl speed`.
- Formato simplificado, no COER: medimos el coste criptográfico, no la interoperabilidad.

## 3. Resultados de coste (1:30-2:30)
**Mostrar:** tabla 1 de la memoria.
- P-256: **53,4 µs por verificación, unas 18 700 por segundo y núcleo**.
- Brainpool: **unas 4 veces más lenta verificando** con la misma seguridad, porque OpenSSL solo tiene código optimizado para P-256.
- Certificado completo: con caché cuesta lo mismo; sin caché, unas 2,4 veces más (se valida otra firma). Añade 125 B al mensaje: la política de ETSI (certificado una vez por segundo) lo resuelve.

## 4. Escalabilidad (2:30-3:20)
**Mostrar:** figura de N_max frente a f.
- N_max = V / f: **unos 1 880 vehículos a 10 Hz con un núcleo y P-256**, más de los que caben en la intersección en atasco (~1 030).
- Pero un canal ITS-G5 solo lleva los mensajes de ~112 vehículos a 10 Hz. **Con estas hipótesis el cuello de botella es el canal, no la CPU**: verificar todo ese tráfico ocupa el 6 % de un núcleo (25 % con Brainpool).
- Si la CPU fuese el límite: procesos (hasta 9x medido en el portátil) y lotes.

## 5. Sensibilidad del modelo (3:20-3:50)
**Mostrar:** tabla de sensibilidad de CAM y CBR.
- La conclusión aguanta al cambiar la carga útil y el CBR: según los casos caben entre 60 y 245 vehículos por canal.
- En el peor caso, la CPU sigue sobrando. Con P-256 hay hasta 16,8 veces más holgura que la necesaria en la hipótesis de referencia; con Brainpool, la holgura baja a 1,8 veces en el caso más exigente.
- Por eso la fila resaltada es la hipótesis de referencia y no el único resultado del estudio.

## 6. Lotes: lo que es modelo (3:50-4:20)
**Mostrar:** figura de lotes.
- No hay verificación por lotes de ECDSA en OpenSSL: **es un modelo por recuento de operaciones, no una medida**.
- Con lotes de 64, unas 2 veces en teoría; exige enviar el punto R, añade latencia y deja de compensar con un 0,7 % de firmas inválidas.

## 7. Validación y límites (4:20-4:40)
**Mostrar:** comprobado y límites.
- Validación: ningún mensaje alterado en un bit verifica; los cocientes frente a OpenSSL están entre 0,78 y 0,98 y se repiten en dos máquinas y dos modos de energía.
- OpenSSL no es independiente, porque `cryptography` lo usa por debajo: sirve para comprobar la medición y no para validar el algoritmo.
- Límites: PC y nube, no una OBU; el modo «Ahorro de energía» hace P-256 un 40 % más lenta. También usamos formato simplificado no COER y un canal sin MAC ni retransmisiones.

## 8. Conclusión (4:40-5:00)
**Mostrar:** conclusión.
- **Con P-256 y caché de certificados, la seguridad no limita la capacidad en una intersección densa: el canal lo hace antes.**
- Si la CPU fuese el límite en una OBU embebida o varios canales: primero procesos, después lotes.

## Preguntas probables y respuesta corta

1. **¿Por qué la mediana y no la media?** Las interrupciones del sistema crean una cola larga a la derecha; la mediana es robusta. El p95 está en la tabla y bajaría V un 10-30 %.
2. **¿OpenSSL es una referencia independiente?** No del todo: `cryptography` usa OpenSSL. Sirve para validar la medición y estimar la sobrecarga de Python (hasta un 22 % al firmar), no para validar el algoritmo.
3. **¿Y en una OBU real?** No se midió. Un ARM de bajo consumo puede ser varias veces más lento, y entonces la CPU sí podría ser el límite: por eso se dan el paralelismo y los lotes.
4. **¿Es seguro el lote?** Con coeficientes z_i uniformes de 128 bits y P-256 de orden primo, un lote con alguna firma falsa pasa con probabilidad ≤ 1/(2¹²⁸ − 1). Sin coeficientes aleatorios, dos firmas falsas podrían compensarse (hay una prueba que lo muestra).
5. **¿Por qué hace falta R y no basta r?** La ecuación del lote necesita el punto. IEEE 1609.2 permite enviar `rSig` como punto comprimido; ese campo lleva x(R), que puede valer r o r + n.
6. **¿Por qué Brainpool si es más lenta?** Las normas la admiten como alternativa a las curvas NIST; el coste depende de la implementación, no de la seguridad.
7. **¿De dónde sale el límite del canal?** 288 B con digest → 536 µs en el aire a 6 Mb/s; con CBR 0,6, ~1 120 mensajes/s. Es una hipótesis simplificada (sin MAC ni retransmisiones).
8. **¿Cómo se reproduce?** README: venv, `requirements.txt` y un comando por prueba; `resultados.md` indica el comando y la máquina de cada tabla.
