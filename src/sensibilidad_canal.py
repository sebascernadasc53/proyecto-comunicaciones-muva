"""Sensibilidad de la conclusión «el límite es el canal, no la CPU» a las hipótesis del canal.

Varía las dos hipótesis de las que más depende el número de vehículos por canal (H6 de
escalabilidad.py): la carga útil del CAM (100, 200 y 300 B; 200 B es la hipótesis base) y el CBR
de referencia (0,4, 0,6 y 1,0; 0,6 es la base). Para cada combinación calcula:

  - lambda: mensajes/s que entrega un canal ITS-G5 con ese CBR (= N_canal a 1 Hz),
  - N_canal a 10 Hz,
  - U: fracción de un núcleo necesaria para verificar lambda mensajes/s (P-256 y Brainpool),
  - holgura = V / lambda: cuántas veces más lento tendría que ser el equipo para que la CPU
    pasase a ser el límite.

No mide nada: usa las verificaciones/s ya medidas por escalabilidad.py (JSON en docs/resultados) y el
modelo de capa física de canal.py. Supone que el coste de verificar no depende de la carga útil
(solo cambia el SHA-256 de los datos, menos de 1 µs por cada 100 B frente a 50-80 µs de ECDSA).

    python src/sensibilidad_canal.py [--datos=docs/resultados/escalabilidad.json] [--json=salida.json]
"""
import json
import os
import sys

from canal import n_canal

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(AQUI, "..", "docs", "resultados", "escalabilidad.json")

CARGAS_B = [100, 200, 300]          # carga útil del CAM (B); base 200
CBRS = [0.4, 0.6, 1.0]              # CBR de referencia; base 0,6
SOBRECARGA_DIGEST_B = 288 - 200     # cabecera + HashedId8 + firma r||s (mensaje con digest, bench_cert.py)
CURVAS = {"P-256": "P-256, 1 núcleo", "Brainpool": "Brainpool P256r1, 1 núcleo"}


def opt(nombre, defecto=None):
    return next((x.split("=", 1)[1] for x in sys.argv[1:] if x.startswith(f"--{nombre}=")), defecto)


def sensibilidad(V):
    """V: dict curva -> verificaciones/s de un núcleo. Devuelve una fila por (carga, CBR)."""
    filas = []
    for carga in CARGAS_B:
        msg = carga + SOBRECARGA_DIGEST_B
        for cbr in CBRS:
            lam = n_canal(msg, 1, cbr=cbr)
            fila = dict(carga_B=carga, mensaje_B=msg, cbr=cbr, mensajes_s=lam,
                        n_canal_10hz=n_canal(msg, 10, cbr=cbr))
            for c, v in V.items():
                fila[f"U_{c}"] = lam / v
                fila[f"holgura_{c}"] = v / lam
            filas.append(fila)
    return filas


def main():
    ruta = opt("datos", DATOS)
    with open(ruta, encoding="utf-8") as fh:
        esc = json.load(fh)["escenarios"]
    V = {c: esc[k] for c, k in CURVAS.items()}
    filas = sensibilidad(V)
    print(f"Datos: {os.path.relpath(ruta)}  |  V (ver/s, 1 núcleo): "
          + ", ".join(f"{c} {v:.0f}" for c, v in V.items()))
    print("\n| Carga útil (B) | Mensaje (B) | CBR | Mensajes/s del canal | N canal a 10 Hz "
          "| CPU P-256 | CPU Brainpool | Holgura P-256 | Holgura Brainpool |")
    print("|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for f in filas:
        base = " **(base)**" if (f["carga_B"], f["cbr"]) == (200, 0.6) else ""
        print(f"| {f['carga_B']}{base} | {f['mensaje_B']} | {f['cbr']:.1f} | {f['mensajes_s']:.0f} "
              f"| {f['n_canal_10hz']:.0f} | {f['U_P-256'] * 100:.1f} % | {f['U_Brainpool'] * 100:.1f} % "
              f"| {f['holgura_P-256']:.1f}x | {f['holgura_Brainpool']:.1f}x |")
    peor = max(filas, key=lambda f: f["mensajes_s"])
    print(f"\nPeor caso para la CPU ({peor['carga_B']} B, CBR {peor['cbr']:.1f}): "
          f"{peor['mensajes_s']:.0f} mensajes/s, {peor['n_canal_10hz']:.0f} vehículos a 10 Hz; "
          f"P-256 ocupa el {peor['U_P-256'] * 100:.0f} % de un núcleo y Brainpool el "
          f"{peor['U_Brainpool'] * 100:.0f} %.")
    limite = all(f[f"U_{c}"] < 1 for f in filas for c in V)
    print("Conclusión: " + ("en todas las combinaciones un núcleo basta, el límite sigue siendo el canal."
                            if limite else "en alguna combinación la CPU pasa a ser el límite."))
    if opt("json"):
        with open(opt("json"), "w", encoding="utf-8") as fh:
            json.dump(dict(fuente=os.path.relpath(ruta), V=V, filas=filas), fh, indent=2, ensure_ascii=False)
        print(f"Guardado en {opt('json')}")


if __name__ == "__main__":
    main()
