# Trazabilidad de las afirmaciones normativas

Cada afirmación del trabajo que depende de una norma, con la cláusula (y la página cuando se ha podido comprobar) y la fuente consultada. Consultas hechas el 10/12/2026; las filas 9, 11 y 12 se completaron el 13/12/2026.

**Estado:**
- **Comprobado**: se ha leído el texto en la fuente indicada.
- **Comprobado (ASN.1)**: se ha leído en los módulos ASN.1 públicos de IEEE 1609.2 que mantiene ETSI (forge.etsi.org, `ITS/asn1/ieee1609.2`). La numeración de cláusulas es la que citan esos módulos. No se ha consultado el PDF de IEEE Std 1609.2-2022, que es de pago, así que las páginas de IEEE no se dan.
- **Hipótesis contrastada**: no hay una cifra normativa; el valor es una hipótesis del trabajo, pero se ha comprobado que cae dentro de lo que usa una fuente de referencia publicada.
- **Pendiente**: no se ha podido comprobar en una fuente primaria (ahora mismo no queda ninguna fila en este estado).

| # | Afirmación en el trabajo | Fuente, cláusula y página | Estado |
|---|---|---|---|
| 1 | Las firmas de 256 bits admitidas son ECDSA con NIST P-256 o con brainpoolP256r1 | IEEE 1609.2, tipo `Signature` (CHOICE `ecdsaNistP256Signature`, `ecdsaBrainpoolP256r1Signature`, ambas `EcdsaP256Signature`), módulo `Ieee1609Dot2BaseTypes` | Comprobado (ASN.1) |
| 2 | ETSI TS 103 097 remite el formato de la firma a IEEE 1609.2 | ETSI TS 103 097 V2.2.1, cl. 5.2, p. 11: la firma «shall contain the ECDSA signature as defined in IEEE Std 1609.2 [1], clauses 6.3.38, 6.3.39 and 5.3.1» | Comprobado |
| 3 | Algoritmos aprobados: ECDSA con SHA-256 o SHA-384 | ETSI TS 103 097 V2.2.1, cl. 4.2, p. 7 | Comprobado |
| 4 | `rSig` es un `EccP256CurvePoint`: puede ir como `x-only` (el entero r) o como punto R `compressed-y-0/1` o sin comprimir, a elección del emisor | IEEE 1609.2, `EcdsaP256Signature` (firma generada según 5.3.1). Descripción del tipo: con FIPS 186-4 se envía r como `x-only`; con SEC 1 se envía R comprimido o sin comprimir «to allow for fast verification». En `x-only`, el valor es un entero mod n | Comprobado (ASN.1) |
| 5 | Si `rSig` es un punto comprimido, lo que se transmite es la coordenada x de R (no r = x mod n). Por eso el receptor debe descomprimir desde esa x (caso x(R) = r + n) | Se deduce del punto 4 y de `EccP256CurvePoint` (codificación según IEEE 1363-2000, 5.5.6) | Comprobado (ASN.1); prueba en `src/test_lotes.py` |
| 6 | `HashedId8` = los 8 últimos bytes (los de menor orden) del hash del certificado codificado | IEEE 1609.2, tipo `HashedId8` (remite a 5.3.9). ETSI TS 103 097 V2.2.1, cl. 5.2, p. 10, remite a IEEE 1609.2 cl. 6.3.26 | Comprobado (ASN.1) |
| 7 | En CAM el `SignerIdentifier` es `digest` por defecto y `certificate` una vez por segundo o inmediatamente al recibir un CAM de un AT desconocido | ETSI TS 103 097 V2.2.1, cl. 7.1.1, pp. 12–13 | Comprobado |
| 8 | Perfil de los certificados de autorización (AT): `issuer` `sha256AndDigest` o `sha384AndDigest`, `id` `none`, sin `certIssuePermissions` | ETSI TS 103 097 V2.2.1, cl. 7.2.1, p. 14 | Comprobado |
| 9 | Hash de firma H(H(datos) ‖ H(firmante)) | IEEE 1609.2, módulo `Ieee1609Dot2` (documentación de los tipos en `docs/Ieee1609Dot2.md` del repositorio de ETSI Forge). En `SignedData.signature`: la firma se calcula según 5.3.1; la entrada de datos es la codificación COER de `tbsData` canonicalizada (6.3.6) y, con firmante `certificate` o `digest`, la entrada del identificador del firmante es la codificación COER del certificado que verifica el SPDU, canonicalizada (6.4.3); con firmante `self` es la cadena vacía. En la descripción de la firma de certificados el texto da la forma explícita «Hash (Data input) \|\| Hash (Signer identifier input)», que ECDSA vuelve a resumir al firmar. Los módulos citan 5.3.1, no la subcláusula 5.3.1.2.2, así que esa numeración sigue sin comprobar. En el código, `certificados.py` usa el certificado como entrada del firmante, como pide la norma; `sender.py`/`receiver.py` (prueba básica) usan la clave pública como «certificado» simplificado | Comprobado (ASN.1) |
| 10 | Un CAM se genera entre 1 y 10 veces por segundo (intervalo de 100 ms a 1000 ms) | ETSI TS 103 900 V2.3.1 (2026-05), cl. 6.1.2, pp. 13–14 (T_GenCamMin = 100 ms, T_GenCamMax = 1000 ms). En la Release 1, EN 302 637-2, cl. 6.1.3 (p. 17 en el borrador V1.3.0) | Comprobado |
| 11 | Tamaño de un CAM (~200 B de carga útil, con contenedor de baja frecuencia) | Ni TS 103 900 ni TS 103 097 fijan un tamaño: depende de los contenedores opcionales. Como referencia, el modelo de tráfico periódico de 3GPP TR 37.885 V15.3.0 (2019-06), cl. 6.1.5, p. 25 (modelo 1, «low intensity»), usa el patrón {300, 190, 190, 190, 190} bytes con un mensaje cada 100 ms. Los 200 B del trabajo están dentro de ese rango de 190–300 B, y `src/sensibilidad_canal.py` prueba 100, 200 y 300 B | Hipótesis contrastada |
| 12 | Capa física ITS-G5 (802.11p, 10 MHz, 6 Mb/s) y CBR de referencia 0,6 para DCC | **Capa física:** ETSI EN 302 663 V1.3.1 (2020-01), cl. 4.2, p. 10: canales de 10 MHz, OFDM a media frecuencia de reloj según IEEE 802.11-2016 cl. 17 (modo OCB, la antigua 802.11p; anexo C.1, p. 17), tasas obligatorias 3, 6 y 12 Mb/s. Anexo C.3, p. 18 (informativo): símbolo OFDM de 8 µs; tabla C.2, p. 19: preámbulo de 32 µs. **6 Mb/s por defecto:** EN 302 663 V1.2.1 (2013-07), cl. 4.3, tabla 2, p. 11: G5-CCH a 5 900 MHz, 10 MHz, tasa por defecto 6 Mb/s (la V1.3.1 ya no fija tasa por defecto). **CBR 0,6:** ETSI TS 102 687 V1.2.1 (2018-04), anexo A (informativo), tabla A.1, p. 10 (Ton máx. 1 ms): estado *Restrictive* con CBR > 60 % (con Ton máx. 500 µs, > 65 %); el enfoque adaptativo usa CBR_target = 0,68 (cl. 5.4, tabla 3, p. 9). Los umbrales del anexo A son un ejemplo de configuración, no un valor obligatorio. No se han comprobado los tamaños de las cabeceras inferiores (`LOWER_LAYERS` en `src/canal.py`) | Comprobado |

## Fuentes

- ETSI TS 103 097 V2.2.1 (2026-03): https://www.etsi.org/deliver/etsi_ts/103000_103099/103097/02.02.01_60/ts_103097v020201p.pdf
- ETSI TS 103 900 V2.3.1 (2026-05): https://etsi.org/deliver/etsi_ts/103900_103999/103900/02.03.01_60/ts_103900v020301p.pdf
- ETSI EN 302 637-2 V1.3.0 (borrador, 2013-08): https://www.etsi.org/deliver/etsi_EN/302600_302699/30263702/01.03.00_20/en_30263702v010300a.pdf
- Módulos ASN.1 de IEEE 1609.2 (ETSI Forge): https://forge.etsi.org/rep/ITS/asn1/ieee1609.2 (documentación de tipos: `docs/Ieee1609Dot2.md`)
- ETSI EN 302 663 V1.3.1 (2020-01): https://www.etsi.org/deliver/etsi_en/302600_302699/302663/01.03.01_60/en_302663v010301p.pdf
- ETSI EN 302 663 V1.2.1 (2013-07): https://www.etsi.org/deliver/etsi_EN/302600_302699/302663/01.02.01_60/en_302663v010201p.pdf
- ETSI TS 102 687 V1.2.1 (2018-04): https://www.etsi.org/deliver/etsi_TS/102600_102699/102687/01.02.01_60/ts_102687v010201p.pdf
- 3GPP TR 37.885 V15.3.0 (2019-06), copia de ATIS: https://atisorg.s3.amazonaws.com/archive/3gpp-documents/Rel15/ATIS.3GPP.37.885.V1530.pdf
