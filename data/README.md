# Datos de entrada: generación de mensajes, claves y certificados sintéticos

El trabajo no usa ningún dataset externo. Los datos de entrada se generan en memoria cada vez que se ejecuta un script y no se guardan en disco, así que esta carpeta solo contiene esta explicación. Los resultados medidos (datos de salida) están en `docs/resultados/` y en `docs/resultados.md`.

## Claves

- Cada vehículo emisor (`VehicleSender` en `src/sender.py`) genera al crearse un par de claves ECDSA con `ec.generate_private_key(curva)` de la biblioteca `cryptography`, que toma la aleatoriedad del sistema operativo. Por eso las claves cambian en cada ejecución.
- Curvas disponibles (`CURVES` en `src/v2x_common.py`): `p256` (NIST P-256, por defecto) y `bp256` (Brainpool P256r1).
- La autoridad de autorización (AA) sintética (`Authority` en `src/certificados.py`) genera su propio par de claves P-256 del mismo modo. Su clave pública comprimida (33 B) es el ancla de confianza del receptor.
- Para el modelo de lotes, `firmas_reales(n, emisores)` en `src/lotes_ecc.py` genera `emisores` claves P-256 y firma con ellas `n` mensajes distintos (`b"CAM" * 66` seguido de un contador de 4 bytes).

## Mensajes CAM sintéticos

- La carga útil la genera `synthetic_cam(n)` en `src/v2x_common.py`: `n` bytes (200 por defecto, `CAM_PAYLOAD_LEN`) que empiezan por `CAM ` y siguen con la secuencia 0, 1, 2, … módulo 256. El contenido es determinista porque a ECDSA solo le importa el tamaño; los 200 B son una hipótesis del orden de un CAM con contenedor de baja frecuencia.
- El emisor (`build_message` en `src/sender.py`) añade una cabecera de 15 B: versión (1 B, valor 3), PSID (4 B, 36 = CAM), instante de generación en µs (8 B, reloj del sistema) y longitud de la carga útil (2 B).
- Después firma con ECDSA y SHA-256 el resumen H(H(cabecera ‖ carga útil) ‖ H(certificado del firmante)) y añade el `HashedId8` del firmante (8 B) y la firma r ‖ s (64 B). El mensaje resultante ocupa 287 B.
- En `src/certificados.py` el identificador del firmante puede ser el `HashedId8` (etiqueta `0x80`, 9 B) o el certificado completo (etiqueta `0x81` + `01 01` + 131 B).
- Formato simplificado inspirado en IEEE 1609.2: no es codificación COER.

## Certificados sintéticos

`Authority.issue()` en `src/certificados.py` construye un certificado de autorización (AT) de 131 B con estos campos:

| Campo | Bytes | Valor |
|---|---:|---|
| Versión, tipo | 2 | 3, 0 (explícito) |
| Emisor | 8 | `HashedId8` de la AA |
| `id`, `cracaId`, `crlSeries` | 6 | ceros |
| Validez | 7 | inicio = ahora − 60 s en `Time32` (segundos desde 2004-01-01), duración 168 h |
| Permisos (`appPermissions`) | 9 | 2 PSID: 36 (CAM) y 37 (DENM) |
| Clave de verificación | 34 | etiqueta + clave pública P-256 comprimida del vehículo |
| Firma de la AA | 65 | etiqueta + r ‖ s sobre H(H(tbsCertificate) ‖ H(certificado de la AA)) |

El `HashedId8` de un certificado son los 8 últimos bytes de su SHA-256. El receptor (`CertReceiver`) comprueba la firma de la AA, la validez y el PSID antes de guardar el certificado en su caché.

## Cómo generar y ver un ejemplo

Desde la raíz del repositorio, con el entorno virtual activado:

```powershell
python -c "import sys; sys.path.insert(0, 'src'); import certificados as C, v2x_common as V; aa = C.Authority(); v = C.CertSender(aa); m = v.build_message(V.synthetic_cam(), signer='certificate'); print(len(v.cert), 'B de certificado;', len(m), 'B de mensaje'); print(m.hex())"
```

Las pruebas (`src/test_basic.py`, `src/test_cert.py`, `src/test_lotes.py`) generan estos mismos datos y comprueban que los mensajes íntegros verifican y que cualquier alteración de un bit no verifica.
