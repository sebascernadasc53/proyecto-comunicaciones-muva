"""Paso 2: medir firma/verificación con miles de repeticiones y mediana; comparar con openssl speed."""
import os, re, shutil, statistics as st, subprocess, sys, time
from sender import VehicleSender
from receiver import VehicleReceiver

_nums = [x for x in sys.argv[1:] if x.isdigit()]
N = int(_nums[0]) if _nums else 5000
WARMUP = 200
tx, rx = VehicleSender(), VehicleReceiver()
rx.learn_certificate(tx.cert)
payload = b"CAM " + bytes(range(60))          # ~64 B de carga útil

def medir(fn, n):
    for _ in range(WARMUP): fn()
    t = []
    for _ in range(n):
        a = time.perf_counter_ns(); fn(); t.append(time.perf_counter_ns() - a)
    t.sort()
    return t

sign_t = medir(lambda: tx.build_message(payload), N)
msg = tx.build_message(payload)
ver_t = medir(lambda: rx.verify(msg), N)


def stats(t):
    n = len(t)
    return dict(med=st.median(t) / 1e3, p5=t[n // 20] / 1e3, p95=t[n * 19 // 20] / 1e3)

def parse_openssl(out):
    """Acepta 'ecdsa (nistp256)' (OpenSSL <=3.x) y 'EC (prime256v1)' (OpenSSL 4.x). Devuelve (sign/s, verify/s)."""
    for line in out.splitlines():
        if "256 bits" in line and ("nistp256" in line or "prime256v1" in line):
            nums = re.findall(r"[\d.]+", line.split(")", 1)[1])
            if len(nums) >= 4:
                return float(nums[-2]), float(nums[-1])
    return None

S, V = stats(sign_t), stats(ver_t)
s_py, v_py = 1e6 / S["med"], 1e6 / V["med"]

print(f"""
=== RESULTADOS  (n={N} repeticiones por operación, tras {WARMUP} de calentamiento) ===
""")
print(f"  firmar     mediana={S['med']:7.1f} µs   p5={S['p5']:7.1f}   p95={S['p95']:7.1f}   -> {s_py:8.0f} op/s")
print(f"  verificar  mediana={V['med']:7.1f} µs   p5={V['p5']:7.1f}   p95={V['p95']:7.1f}   -> {v_py:8.0f} op/s")
print(f"  Verificar cuesta {V['med']/S['med']:.1f}x más que firmar.")

def buscar_openssl():
    """Orden: argumento --openssl=RUTA, variable OPENSSL_EXE, PATH, instalaciones dedicadas y, al final, Git."""
    arg = next((x.split("=", 1)[1] for x in sys.argv if x.startswith("--openssl=")), None)
    pf = [os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramW6432", r"C:\Program Files")]
    dedicadas = [os.path.join(p, d, "bin", "openssl.exe") for p in pf
                 for d in ("OpenSSL-Win64", "OpenSSL", "OpenSSL-Win32")]
    cand = [arg, os.environ.get("OPENSSL_EXE"), shutil.which("openssl"), *dedicadas,
            r"C:\ProgramData\chocolatey\bin\openssl.exe",
            r"C:\Program Files\Git\mingw64\bin\openssl.exe",
            r"C:\Program Files\Git\usr\bin\openssl.exe"]      # MSYS2: suele ir SIN optimizar
    return next((c.strip('"') for c in cand if c and os.path.isfile(c.strip('"'))), None)


exe = buscar_openssl()
print("\n=== REFERENCIA: openssl speed ecdsap256 (1 hilo, ~3 s por prueba) ===")
if exe is None:
    print("No se encontró openssl. Instálalo o usa --openssl=RUTA (ver instrucciones anteriores).")
    sys.exit(0)
print("Usando:", exe)
print(subprocess.run([exe, "version"], capture_output=True, text=True).stdout.strip())
out = subprocess.run([exe, "speed", "-seconds", "3", "ecdsap256"], capture_output=True, text=True).stdout

r = parse_openssl(out)
if r is None:
    print("  No pude interpretar la salida de openssl; compara a mano sign/s y verify/s.")
    sys.exit(0)
s_o, v_o = r
print(f"\n  openssl: firmar={s_o:.0f} op/s ({1e6/s_o:.1f} µs/op)   verificar={v_o:.0f} op/s ({1e6/v_o:.1f} µs/op)")

print(f"""
=== COMPARACIÓN Python vs openssl ===
  Cociente = ops/s de Python ÷ ops/s de openssl.
    firmar    : {s_py/s_o:.2f}x   sobrecarga ≈ {S['med']-1e6/s_o:+.1f} µs por firma     ({(1-s_py/s_o)*100:+.0f} %)
    verificar : {v_py/v_o:.2f}x   sobrecarga ≈ {V['med']-1e6/v_o:+.1f} µs por verificación ({(1-v_py/v_o)*100:+.0f} %)
.""")
