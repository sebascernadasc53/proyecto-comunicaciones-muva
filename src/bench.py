"""Paso 2: medir firma/verificación con miles de repeticiones y mediana para NIST P-256 y
Brainpool P256r1; comparar cada curva con su referencia en openssl speed.

Uso:
    python src/bench.py [N] [--curve=all|p256|bp256] [--payload=BYTES] [--seconds=S]
                        [--openssl=RUTA] [--no-openssl] [--json=FICHERO]
                        [--hist-dir=CARPETA] [--no-hist]

Por defecto guarda un histograma por curva (firma arriba, verificación abajo) en docs/figuras/.
"""
import json, os, platform, re, shutil, statistics as st, subprocess, sys, time

import cryptography
from cryptography.hazmat.backends.openssl import backend as _ossl_backend
from sender import VehicleSender
from receiver import VehicleReceiver
from v2x_common import CAM_PAYLOAD_LEN, CURVES, synthetic_cam


def opt(nombre, defecto=None):
    return next((x.split("=", 1)[1] for x in sys.argv[1:] if x.startswith(f"--{nombre}=")), defecto)


_nums = [x for x in sys.argv[1:] if x.isdigit()]
N = int(_nums[0]) if _nums else 5000
WARMUP = 200
PAYLOAD_LEN = int(opt("payload", CAM_PAYLOAD_LEN))
OSSL_SECONDS = int(opt("seconds", 3))
HIST_DIR = opt("hist-dir", os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "figuras")))
_c = opt("curve", "all")
SEL = list(CURVES) if _c == "all" else [_c]
for c in SEL:
    if c not in CURVES:
        sys.exit(f"Curva desconocida {c!r}; opciones: all, {', '.join(CURVES)}")

# Algoritmo de openssl speed y nombres con los que aparece en su salida, por curva
OPENSSL_ALG = {
    "p256": ("ecdsap256", ("nistp256", "prime256v1", "P-256")),
    "bp256": ("ecdsabrp256r1", ("brainpoolP256r1",)),
}


def medir(fn, n):
    for _ in range(WARMUP): fn()
    t = []
    for _ in range(n):
        a = time.perf_counter_ns(); fn(); t.append(time.perf_counter_ns() - a)
    t.sort()
    return t


def histograma(c, sign_t, ver_t, carpeta):
    """Figura por curva: histograma de tiempos de firma (arriba) y de verificación (abajo), en µs."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 7))
    for ax, t, op, color in ((a1, sign_t, "firma", "tab:blue"), (a2, ver_t, "verificación", "tab:orange")):
        us = [x / 1e3 for x in t]
        hi = us[len(us) * 99 // 100]                 # recorta el 1 % más lento para que se vea la forma
        ax.hist([x for x in us if x <= hi], bins=80, color=color, alpha=0.85)
        med = st.median(us)
        ax.axvline(med, color="k", ls="--", lw=1, label=f"mediana = {med:.1f} µs")
        ax.set_title(f"{CURVES[c].name}: tiempo de {op} (n={len(us)}, sin el 1 % más lento)")
        ax.set_xlabel(f"Tiempo de {op} (µs)")
        ax.set_ylabel("Número de repeticiones")
        ax.grid(True)
        ax.legend()
    fig.tight_layout()
    os.makedirs(carpeta, exist_ok=True)
    f = os.path.join(carpeta, f"hist_{c}.png")
    fig.savefig(f, dpi=120)
    plt.close(fig)
    return f


def stats(t):
    n = len(t)
    return dict(med=st.median(t) / 1e3, p5=t[n // 20] / 1e3, p95=t[n * 19 // 20] / 1e3)


payload = synthetic_cam(PAYLOAD_LEN)
print(f"Python {platform.python_version()} | cryptography {cryptography.__version__} "
      f"({_ossl_backend.openssl_version_text()}) | {platform.platform()} | {platform.processor() or platform.machine()}")
print(f"\n=== RESULTADOS  (n={N} repeticiones por operación, tras {WARMUP} de calentamiento; "
      f"carga útil {PAYLOAD_LEN} B) ===\n")

res = {}
for c in SEL:
    tx, rx = VehicleSender(c), VehicleReceiver(c)
    rx.learn_certificate(tx.cert)
    msg = tx.build_message(payload)
    assert rx.verify(msg)
    sign_t = medir(lambda: tx.build_message(payload), N)
    ver_t = medir(lambda: rx.verify(msg), N)
    S, V = stats(sign_t), stats(ver_t)
    res[c] = dict(curve=CURVES[c].name, msg_len=len(msg), sign=S, verify=V,
                  sign_ops=1e6 / S["med"], verify_ops=1e6 / V["med"])
    print(f"  [{c:5s}] {CURVES[c].name}  (mensaje firmado: {len(msg)} B)")
    print(f"    firmar     mediana={S['med']:7.1f} µs   p5={S['p5']:7.1f} µs   p95={S['p95']:7.1f} µs   -> {1e6/S['med']:8.0f} op/s")
    print(f"    verificar  mediana={V['med']:7.1f} µs   p5={V['p5']:7.1f} µs   p95={V['p95']:7.1f} µs   -> {1e6/V['med']:8.0f} op/s")
    print(f"    Verificar cuesta {V['med']/S['med']:.1f}x más que firmar.")
    if "--no-hist" not in sys.argv:
        try:
            print("    Histograma:", histograma(c, sign_t, ver_t, HIST_DIR))
        except ImportError:
            print("    (matplotlib no instalado: se omite el histograma; pip install -r requirements.txt)")
    print()

if "p256" in res and "bp256" in res:
    p, b = res["p256"], res["bp256"]
    print("  Brainpool P256r1 / NIST P-256 (cociente de medianas de tiempo):")
    print(f"    firmar    : {b['sign']['med']/p['sign']['med']:.2f}x")
    print(f"    verificar : {b['verify']['med']/p['verify']['med']:.2f}x")


def parse_openssl(out, alias):
    """Acepta 'ecdsa (nistp256)' (OpenSSL <=3.x) y 'EC (prime256v1)' (OpenSSL 4.x). Devuelve (sign/s, verify/s)."""
    for line in out.splitlines():
        if "256 bits" in line and any(f"({a})" in line for a in alias):
            nums = re.findall(r"[\d.]+", line.split(")", 1)[1])
            if len(nums) >= 4:
                return float(nums[-2]), float(nums[-1])
    return None


def buscar_openssl():
    """Orden: argumento --openssl=RUTA, variable OPENSSL_EXE, PATH, instalaciones dedicadas y, al final, Git."""
    pf = [os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramW6432", r"C:\Program Files")]
    dedicadas = [os.path.join(p, d, "bin", "openssl.exe") for p in pf
                 for d in ("OpenSSL-Win64", "OpenSSL", "OpenSSL-Win32")]
    cand = [opt("openssl"), os.environ.get("OPENSSL_EXE"), shutil.which("openssl"), *dedicadas,
            r"C:\ProgramData\chocolatey\bin\openssl.exe",
            r"C:\Program Files\Git\mingw64\bin\openssl.exe",
            r"C:\Program Files\Git\usr\bin\openssl.exe"]      # MSYS2: suele ir SIN optimizar
    return next((c.strip('"') for c in cand if c and os.path.isfile(c.strip('"'))), None)


def guardar_json():
    f = opt("json")
    if f:
        meta = dict(n=N, warmup=WARMUP, payload_len=PAYLOAD_LEN, python=platform.python_version(),
                    cryptography=cryptography.__version__, platform=platform.platform())
        with open(f, "w", encoding="utf-8") as fh:
            json.dump(dict(meta=meta, results=res), fh, indent=2, ensure_ascii=False)
        print(f"\nResultados guardados en {f}")


exe = None if "--no-openssl" in sys.argv else buscar_openssl()
algs = [OPENSSL_ALG[c][0] for c in SEL]
print(f"\n=== REFERENCIA: openssl speed {' '.join(algs)} (1 hilo, ~{OSSL_SECONDS} s por prueba) ===")
if exe is None:
    print("Se omite openssl (no encontrado o --no-openssl). Instálalo o usa --openssl=RUTA.")
    guardar_json(); sys.exit(0)
print("Usando:", exe)
print(subprocess.run([exe, "version"], capture_output=True, text=True).stdout.strip())
out = subprocess.run([exe, "speed", "-seconds", str(OSSL_SECONDS), *algs], capture_output=True, text=True).stdout

print("\n=== COMPARACIÓN Python vs openssl ===")
print("  Cociente = ops/s de Python ÷ ops/s de openssl.")
for c in SEL:
    r = parse_openssl(out, OPENSSL_ALG[c][1])
    if r is None:
        print(f"  [{c}] No pude interpretar la salida de openssl; compara a mano sign/s y verify/s.")
        continue
    s_o, v_o = r
    R = res[c]
    R["openssl"] = dict(sign_ops=s_o, verify_ops=v_o)
    print(f"  [{c:5s}] openssl: firmar={s_o:.0f} op/s ({1e6/s_o:.1f} µs/op)   verificar={v_o:.0f} op/s ({1e6/v_o:.1f} µs/op)")
    print(f"          firmar    : {R['sign_ops']/s_o:.2f}x   sobrecarga ≈ {R['sign']['med']-1e6/s_o:+.1f} µs por firma     ({(1-R['sign_ops']/s_o)*100:+.0f} %)")
    print(f"          verificar : {R['verify_ops']/v_o:.2f}x   sobrecarga ≈ {R['verify']['med']-1e6/v_o:+.1f} µs por verificación ({(1-R['verify_ops']/v_o)*100:+.0f} %)")
    if not 0.1 <= R["verify_ops"] / v_o <= 10:
        print("          ¡AVISO! difieren en más de un orden de magnitud: revisa la medición.")
guardar_json()
