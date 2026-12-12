"""Paso 5: modelo de escalabilidad y verificación por lotes.

1. Coste por verificación en un núcleo (mediana de miles de repeticiones): P-256 y Brainpool P256r1
   con digest, P-256 con certificado sin caché, y la parte del coste que no es ECDSA (parseo + hash).
2. Verificación en paralelo: rendimiento agregado (verificaciones/s) con 1..K procesos y 1..K hilos.
3. Verificación por lotes: `cryptography` no la ofrece; se modela con el recuento de multiplicaciones
   en F_p de `lotes_ecc.py` (individual frente a lote de n firmas) y se aplica al tiempo medido
   (ley de Amdahl: solo se acelera la parte de curva elíptica).
4. Modelo de escalabilidad: N_max = capacidad de verificación / f, para f = 1..10 mensajes/s por
   vehículo, frente al límite del canal (CBR) y a la ocupación física de una intersección densa.

Uso:
    python src/escalabilidad.py [N] [--seconds=S] [--workers=K] [--batch-max=B] [--rho=R]
                                [--json=FICHERO] [--fig-dir=CARPETA] [--no-plots] [--quick]

    N           repeticiones por operación para las medianas (por defecto 5000)
    --seconds   duración de cada medida de rendimiento en paralelo (por defecto 2 s)
    --workers   número máximo de procesos/hilos (por defecto, los núcleos lógicos del equipo)
    --batch-max mayor tamaño de lote del modelo (potencia de 2, por defecto 1024)
    --rho       fracción de cada núcleo dedicada a verificar (por defecto 1.0)
    --quick     prueba rápida (N=500, 0,5 s, lotes hasta 64)

Las hipótesis están en HIPOTESIS (abajo), en la salida del script y en docs/resultados.md (Test 5).
"""
import json, math, multiprocessing as mp, os, platform, random, statistics as st, sys, threading, time

import cryptography

HIPOTESIS = """\
H1  Intersección densa: todos los vehículos están en alcance radio y se oyen entre sí; cada uno emite
    f mensajes/s (CAM, 1-10 Hz según EN 302 637-2) y el receptor verifica TODOS los mensajes
    (sin verificación bajo demanda ni descarte por relevancia).
H2  Capacidad de CPU = verificaciones/s medidas × rho (fracción de CPU para seguridad). N_max = V / f.
    Se usa la MEDIANA del coste por verificación; la cola (p95) reduciría la cifra un 10-30 %.
H3  Mensajes con digest y certificado del emisor en caché (caso normal); se da también el peor caso
    (certificado completo validado en cada mensaje, sin caché). No se cuenta la firma propia
    (≤ 10/s, despreciable) ni el resto de la pila (GeoNetworking, aplicación).
H4  Paralelo: mensajes independientes repartidos entre procesos/hilos sin coste de reparto. La
    capacidad con K núcleos = capacidad de 1 núcleo × aceleración medida con K procesos (incluye el
    efecto de turbo, SMT y caché compartida de este equipo), acotada a K por prudencia.
H5  Lotes: no implementado en OpenSSL; aceleración teórica S(n) = n·M_ind / M_lote(n) contada en
    multiplicaciones de F_p (lotes_ecc.py), variante ECDSA* con R comprimido (1609.2 permite enviar
    r como punto comprimido; R se descomprime desde la x de rSig, que puede ser r o r + n), z_i
    uniformes en [1, 2^128), emisores distintos en el lote, todas las firmas
    válidas. Se aplica solo a la parte ECDSA del tiempo medido: t(n) = t_resto + t_ecdsa / S(n).
H6  Canal: un canal ITS-G5 de 10 MHz a 6 Mb/s, CBR de referencia 0,6 (ver canal.py).
H7  Ocupación física: radio de alcance R, accesos × sentidos × carriles, un vehículo cada d metros
    (atasco d≈7 m; tráfico denso en movimiento d≈15-20 m).
"""

# --- Opciones ------------------------------------------------------------------------------
def opt(nombre, defecto=None):
    return next((x.split("=", 1)[1] for x in sys.argv[1:] if x.startswith(f"--{nombre}=")), defecto)


QUICK = "--quick" in sys.argv
_nums = [x for x in sys.argv[1:] if x.isdigit()]
NREP = int(_nums[0]) if _nums else (500 if QUICK else 5000)
WARMUP = 200
SECONDS = float(opt("seconds", 0.5 if QUICK else 2))
WORKERS = int(opt("workers", os.cpu_count() or 1))
BATCH_MAX = int(opt("batch-max", 64 if QUICK else 1024))
RHO = float(opt("rho", 1.0))
FIG_DIR = opt("fig-dir", os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                       "..", "docs", "figuras")))
RATES = list(range(1, 11))
LATENCIA_MS = 100             # presupuesto de latencia de un CAM (TR 102 638 / TS 22.185: 100 ms)
EMISORES_SIM = 64             # emisores distintos en el banco de pruebas en paralelo

# Ocupación física de la intersección (H7)
INTERSECCION = dict(accesos=4, sentidos=2, carriles=3, radio_m=300)
SEPARACIONES_M = {"atasco (7 m)": 7, "denso en movimiento (20 m)": 20}


def vehiculos_interseccion(sep_m, accesos=4, sentidos=2, carriles=3, radio_m=300):
    return accesos * sentidos * carriles * radio_m / sep_m


# --- 1. Coste por verificación en un núcleo -----------------------------------------------------
def medir(fn, n=NREP):
    for _ in range(WARMUP):
        fn()
    t = []
    for _ in range(n):
        a = time.perf_counter_ns(); fn(); t.append(time.perf_counter_ns() - a)
    t.sort()
    return dict(med=st.median(t) / 1e3, p5=t[n // 20] / 1e3, p95=t[n * 19 // 20] / 1e3)


class _SinECDSA:
    """Clave pública ficticia: verify() no hace nada. Sirve para medir el coste que no es ECDSA."""

    def verify(self, *a):
        return None


def coste_un_nucleo():
    from sender import VehicleSender
    from receiver import VehicleReceiver
    from certificados import CertSender, CertReceiver
    from v2x_common import synthetic_cam
    payload = synthetic_cam()
    out = {}
    for c in ("p256", "bp256"):
        tx, rx = VehicleSender(c), VehicleReceiver(c)
        rx.learn_certificate(tx.cert)
        m = tx.build_message(payload)
        assert rx.verify(m)
        out[c] = medir(lambda: rx.verify(m))
        if c == "p256":                                   # parte que no es ECDSA
            sid = next(iter(rx.known))
            rx.known[sid] = (rx.known[sid][0], _SinECDSA())
            out["p256_resto"] = medir(lambda: rx.verify(m))
    txc = CertSender()
    cold = CertReceiver(use_cache=False)
    mc = txc.build_message(payload, signer="certificate")
    assert cold.verify(mc)
    out["p256_cert_sin_cache"] = medir(lambda: cold.verify(mc))
    return out


# --- 2. Rendimiento en paralelo ---------------------------------------------------------------
def _preparar(curve="p256", emisores=EMISORES_SIM, seed=0):
    from sender import VehicleSender
    from receiver import VehicleReceiver
    from v2x_common import synthetic_cam
    rx = VehicleReceiver(curve)
    msgs = []
    for _ in range(emisores):
        tx = VehicleSender(curve)
        rx.learn_certificate(tx.cert)
        msgs.append(tx.build_message(synthetic_cam()))
    random.Random(seed).shuffle(msgs)
    return rx, msgs


def _bucle(rx, msgs, t0, dur):
    """Verifica mensajes en bucle desde t0 durante dur segundos. Devuelve (verificaciones, segundos)."""
    while time.perf_counter() < t0:
        pass
    n, i, k = 0, 0, len(msgs)
    fin = t0 + dur
    while True:
        for _ in range(32):
            if not rx.verify(msgs[i]):
                raise RuntimeError("mensaje válido rechazado")
            i = (i + 1) % k
        n += 32
        if time.perf_counter() >= fin:
            return n, time.perf_counter() - t0


def _trabajador_proceso(args):
    curve, dur, t_inicio_wall, seed = args
    rx, msgs = _preparar(curve, seed=seed)
    # Reloj común: tiempo de pared (perf_counter no es comparable entre procesos)
    t0 = time.perf_counter() + max(0.0, t_inicio_wall - time.time())
    return _bucle(rx, msgs, t0, dur)


def rendimiento_procesos(k, curve="p256", dur=SECONDS):
    """Verificaciones/s agregadas con k procesos que arrancan a la vez."""
    with mp.Pool(k) as pool:
        inicio = time.time() + 1.0 + 0.1 * k          # margen para crear y preparar los procesos
        res = pool.map(_trabajador_proceso, [(curve, dur, inicio, s) for s in range(k)])
    return sum(n / s for n, s in res)


def rendimiento_hilos(k, curve="p256", dur=SECONDS):
    """Verificaciones/s agregadas con k hilos de un mismo proceso (cada uno con su receptor)."""
    preparados = [_preparar(curve, seed=s) for s in range(k)]
    t0 = time.perf_counter() + 0.2
    res = [None] * k

    def run(j):
        res[j] = _bucle(*preparados[j], t0, dur)

    hs = [threading.Thread(target=run, args=(j,)) for j in range(k)]
    for h in hs:
        h.start()
    for h in hs:
        h.join()
    return sum(n / s for n, s in res)


def paralelo(max_k=WORKERS, repes=3):
    ks = sorted({1, 2, *range(2, max_k + 1, 2), max_k})
    ks = [k for k in ks if k <= max_k]
    out = {"k": ks, "procesos": [], "hilos": []}
    for k in ks:
        out["procesos"].append(st.median(rendimiento_procesos(k) for _ in range(repes)))
        out["hilos"].append(st.median(rendimiento_hilos(k) for _ in range(repes)))
        print(f"    k={k:2d}  procesos={out['procesos'][-1]:9.0f} ver/s   hilos={out['hilos'][-1]:9.0f} ver/s")
    return out


# --- 3. Verificación por lotes (modelo con recuento de operaciones) -----------------------------
def modelo_lotes(batch_max=BATCH_MAX):
    import lotes_ecc as L
    tam = [2 ** i for i in range(int(math.log2(batch_max)) + 1)]
    firmas = L.firmas_reales(batch_max)
    # Correctitud: el lote válido se acepta y uno con un bit alterado se rechaza
    assert all(L.verificar_individual(f) for f in firmas[:8])
    malo = list(firmas[:16]); malo[7] = L.alterar(malo[7])
    assert L.verificar_lote(firmas[:16]) and not L.verificar_lote(malo)
    # Coste individual: media sobre 32 firmas (la recodificación de u1, u2 varía un poco con el valor)
    m_ind = st.mean(L.contar(L.verificar_individual, f)[1] for f in firmas[:32])
    out = {"n": tam, "M_individual": m_ind, "M_lote_comprimido": [], "M_lote_completo": [],
           "M_lote_10_por_emisor": []}
    for n in tam:
        lote = firmas[:n]
        for R in lote:                         # para la variante con R completo (sin comprimir)
            R.R = L.decompress(L.x_de_R(R), R.y_bit)
        ok1, m1 = L.contar(L.verificar_lote, lote)
        ok2, m2 = L.contar(L.verificar_lote, lote, descomprimir=False)
        assert ok1 and ok2
        out["M_lote_comprimido"].append(m1)
        out["M_lote_completo"].append(m2)
    # Caso de referencia: varios mensajes del mismo emisor en el lote (se suman los coeficientes de Q)
    rep = L.firmas_reales(min(batch_max, 256), emisores=max(1, min(batch_max, 256) // 10))
    for n in tam:
        if n <= len(rep):
            ok, m = L.contar(L.verificar_lote, rep[:n]); assert ok
            out["M_lote_10_por_emisor"].append(m)
    out["S_comprimido"] = [n * m_ind / m for n, m in zip(tam, out["M_lote_comprimido"])]
    out["S_completo"] = [n * m_ind / m for n, m in zip(tam, out["M_lote_completo"])]
    out["S_10_por_emisor"] = [n * m_ind / m for n, m in zip(tam, out["M_lote_10_por_emisor"])]
    return out


def coste_con_fallos(S, tam, eps, n, rng, ensayos=400):
    """Coste relativo por firma (1 = verificación individual) de un lote de n con fracción eps de
    firmas inválidas, si al fallar el lote se busca la culpable dividiéndolo en mitades
    (búsqueda binaria recursiva). Usa C(m) = m / S(m) interpolando en log2(m)."""
    def C(m):
        if m <= 1:
            return 1.0
        x = math.log2(m)
        i = min(int(x), len(tam) - 2)
        s = S[i] + (S[i + 1] - S[i]) * (x - i)
        return m / s

    def coste(malas, m):
        c = C(m)
        if m == 1 or malas == 0:
            return c
        mit = m // 2
        izq = sum(1 for _ in range(malas) if rng.random() < mit / m)   # aproximación hipergeométrica
        izq = min(izq, mit)
        return c + coste(izq, mit) + coste(malas - izq, m - mit)

    tot = 0.0
    for _ in range(ensayos):
        malas = sum(1 for _ in range(n) if rng.random() < eps)
        tot += coste(malas, n)
    return tot / ensayos / n


# --- 4. Modelo de escalabilidad ---------------------------------------------------------------
def main():
    import certificados  # noqa: F401  (comprueba que el entorno está completo antes de medir)
    from canal import CBR_LIMIT, n_canal
    from cryptography.hazmat.backends.openssl import backend as ob
    print(f"Python {platform.python_version()} | cryptography {cryptography.__version__} "
          f"({ob.openssl_version_text()}) | {platform.platform()} | {os.cpu_count()} núcleos lógicos")
    print("\n=== HIPÓTESIS ===\n" + HIPOTESIS)

    print(f"=== 1. COSTE POR VERIFICACIÓN, 1 núcleo (n={NREP}, mediana) ===")
    c1 = coste_un_nucleo()
    etiquetas = {"p256": "P-256, digest", "bp256": "Brainpool P256r1, digest",
                 "p256_cert_sin_cache": "P-256, certificado sin caché",
                 "p256_resto": "P-256: parte no ECDSA (parseo+hash)"}
    for k, v in c1.items():
        print(f"  {etiquetas[k]:38s} mediana={v['med']:7.1f} µs  p5={v['p5']:7.1f}  p95={v['p95']:7.1f}"
              f"  -> {1e6 / v['med']:8.0f} ver/s")
    t_tot, t_resto = c1["p256"]["med"], c1["p256_resto"]["med"]
    t_ecdsa = t_tot - t_resto

    print(f"\n=== 2. VERIFICACIÓN EN PARALELO (P-256, {SECONDS:g} s por medida, mediana de 3) ===")
    par = paralelo()
    v1 = par["procesos"][0]
    for k, vp, vh in zip(par["k"], par["procesos"], par["hilos"]):
        print(f"    k={k:2d}  aceleración procesos={vp / v1:4.2f}x (eficiencia {vp / v1 / k * 100:3.0f} %)"
              f"   hilos={vh / v1:4.2f}x")

    print(f"\n=== 3. VERIFICACIÓN POR LOTES (modelo, P-256, lotes de 1 a {BATCH_MAX}) ===")
    lotes = modelo_lotes()
    print(f"  Verificación individual: {lotes['M_individual']:.0f} multiplicaciones en F_p (media de 32 firmas)")
    print(f"  {'n':>5s} {'M/firma R comp.':>15s} {'S(n) comp.':>10s} {'S(n) R compl.':>13s} "
          f"{'S(n) 10/emisor':>14s} {'t/firma (µs)':>12s} {'ver/s 1 núcleo':>14s}")
    lotes["t_por_firma_us"], lotes["ver_s"] = [], []
    for i, n in enumerate(lotes["n"]):
        s = lotes["S_comprimido"][i]
        t = t_resto + t_ecdsa / s
        lotes["t_por_firma_us"].append(t); lotes["ver_s"].append(1e6 / t)
        lotes.setdefault("ganancia_total", []).append(t_tot / t)
        s10 = lotes["S_10_por_emisor"][i] if i < len(lotes["S_10_por_emisor"]) else float("nan")
        print(f"  {n:5d} {lotes['M_lote_comprimido'][i] / n:15.0f} {s:10.2f} {lotes['S_completo'][i]:13.2f} "
              f"{s10:14.2f} {t:12.1f} {1e6 / t:14.0f}")
    rng = random.Random(7)
    n_ref = 64 if 64 in lotes["n"] else lotes["n"][-1]
    epsilons = [0, 0.001, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2]
    fallos = [coste_con_fallos(lotes["S_comprimido"], lotes["n"], e, n_ref, rng) for e in epsilons]
    lotes["fallos"] = dict(n=n_ref, eps=epsilons, coste_relativo=fallos)
    print(f"\n  Lote de {n_ref} con firmas inválidas (búsqueda binaria de culpables), coste relativo por firma:")
    for e, c in zip(epsilons, fallos):
        print(f"    {e * 100:5.1f} % inválidas -> {c:4.2f}x el coste individual"
              + ("   (peor que verificar una a una)" if c > 1 else ""))

    i_ref = lotes["n"].index(n_ref)
    v_lote = lotes["ver_s"][i_ref]
    v_bp = 1e6 / c1["bp256"]["med"]
    v_cold = 1e6 / c1["p256_cert_sin_cache"]["med"]
    v_1 = 1e6 / t_tot
    K = par["k"][-1]
    acel_k = min(par["procesos"][-1] / par["procesos"][0], K)   # >K sería ruido de medida
    v_k = v_1 * acel_k                 # mediana de 1 núcleo × aceleración medida con K procesos
    escenarios = {
        f"P-256, 1 núcleo": v_1,
        f"P-256, {K} núcleos (aceleración medida)": v_k,
        f"P-256, 1 núcleo + lotes de {n_ref} (modelo)": v_lote,
        f"P-256 cert. sin caché, 1 núcleo": v_cold,
        f"Brainpool P256r1, 1 núcleo": v_bp,
    }
    print(f"\n=== 4. NÚMERO MÁXIMO DE VEHÍCULOS (rho={RHO:g}) ===")
    print(f"  Capacidad de verificación V (ver/s): " + ", ".join(f"{k}: {v:.0f}" for k, v in escenarios.items()))
    msg_dig = 288                                 # mensaje seguro con digest (bench_cert.py)
    canal = {f: n_canal(msg_dig, f) for f in RATES}
    fis = {k: vehiculos_interseccion(d, **INTERSECCION) for k, d in SEPARACIONES_M.items()}
    print(f"  {'escenario':44s}" + "".join(f"{f:>7d}" for f in RATES) + "   (f, mensajes/s por vehículo)")
    tabla = {}
    for k, v in escenarios.items():
        tabla[k] = [math.floor(RHO * v / f) for f in RATES]
        print(f"  {k:44s}" + "".join(f"{x:7d}" for x in tabla[k]))
    print(f"  {'Canal, CBR ' + str(CBR_LIMIT) + ' (digest, 288 B)':44s}" + "".join(f"{canal[f]:7.0f}" for f in RATES))
    print("\n  Vehículos presentes en la intersección (H7): "
          + ", ".join(f"{k}: {v:.0f}" for k, v in fis.items()))
    for k, v in escenarios.items():
        f_max = RHO * v / fis["atasco (7 m)"]
        print(f"  {k:44s} soporta un atasco de {fis['atasco (7 m)']:.0f} vehículos hasta f = {f_max:5.1f} Hz")
    # El canal acota la tasa de mensajes que llega al receptor, sea cual sea N·f
    lam_canal = n_canal(msg_dig, 1)                   # mensajes/s con CBR 0,6
    lam_canal1 = n_canal(msg_dig, 1, cbr=1.0)
    print(f"\n  Un canal ITS-G5 entrega como mucho {lam_canal:.0f} mensajes/s con CBR {CBR_LIMIT} "
          f"({lam_canal1:.0f} con el canal saturado). Ocupación de CPU necesaria para verificarlos:")
    for k, v in escenarios.items():
        print(f"    {k:44s} {lam_canal / v * 100:5.1f} %  ({lam_canal1 / v * 100:5.1f} % saturado)")
    res_canal = dict(mensajes_s_cbr=lam_canal, mensajes_s_saturado=lam_canal1)
    # Latencia: el lote debe llenarse y procesarse dentro del presupuesto de un CAM. La tasa de llegada
    # está acotada por el canal (lam_canal), no por N·f.
    lam = lam_canal
    n_lat = [n for i, n in enumerate(lotes["n"])
             if n / lam * 1e3 + n * lotes["t_por_firma_us"][i] / 1e3 <= LATENCIA_MS]
    n_lat = max(n_lat) if n_lat else 1
    i_lat = lotes["n"].index(n_lat)
    lotes["latencia"] = dict(lam=lam, presupuesto_ms=LATENCIA_MS, n_max=n_lat,
                             ganancia=lotes["ganancia_total"][i_lat])
    print(f"\n  Latencia: con {lam:.0f} mensajes/s (canal con CBR {CBR_LIMIT}) un lote de n tarda n/λ en llenarse."
          f" Mayor lote (potencia de 2) que cabe en {LATENCIA_MS} ms: n = {n_lat}"
          f" ({n_lat / lam * 1e3:.0f} ms de espera + {n_lat * lotes['t_por_firma_us'][i_lat] / 1e3:.1f} ms de cálculo),"
          f" ganancia {lotes['ganancia_total'][i_lat]:.2f}x.")

    res = dict(meta=dict(python=platform.python_version(), cryptography=cryptography.__version__,
                         openssl=ob.openssl_version_text(), platform=platform.platform(),
                         cpus=os.cpu_count(), nrep=NREP, seconds=SECONDS, rho=RHO),
               un_nucleo=c1, paralelo=par, lotes=lotes, escenarios=escenarios, n_max=tabla,
               canal={str(f): canal[f] for f in RATES}, canal_mensajes=res_canal, interseccion=fis)
    if opt("json"):
        with open(opt("json"), "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=2, ensure_ascii=False)
        print(f"\nResultados guardados en {opt('json')}")
    if "--no-plots" not in sys.argv:
        try:
            for f in figuras(res):
                print("Figura:", f)
        except ImportError:
            print("(matplotlib no instalado: se omiten las figuras; pip install -r requirements.txt)")


# --- Figuras ----------------------------------------------------------------------------------
def figuras(res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(FIG_DIR, exist_ok=True)
    files = []

    # (a) N_max frente a f
    fig, ax = plt.subplots(figsize=(8, 6.4))
    estilos = ["-o", "-s", "-^", "-v", "-D"]
    for (k, v), s in zip(res["escenarios"].items(), estilos):
        ax.plot(RATES, [RHO * v / f for f in RATES], s, ms=4, label=k)
    ax.plot(RATES, [res["canal"][str(f)] for f in RATES], "k--", label="Canal ITS-G5, CBR 0,6 (digest)")
    for (k, v), c in zip(res["interseccion"].items(), ["0.70", "0.85"]):
        ax.axhline(v, color=c, lw=6, alpha=0.9, zorder=0, label=f"Vehículos en la intersección, {k}")
    ax.set_yscale("log")
    ax.set_xlabel("Mensajes por segundo y vehículo, f (Hz)")
    ax.set_ylabel("Número máximo de vehículos, N = V / f")
    ax.set_title("Vehículos cuyos mensajes se pueden verificar (CPU) frente al canal")
    ax.set_xticks(RATES)
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2)
    fig.tight_layout()
    files.append(os.path.join(FIG_DIR, "escalabilidad_nmax.png")); fig.savefig(files[-1], dpi=130); plt.close(fig)

    # (b) Paralelo
    par = res["paralelo"]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    v1 = par["procesos"][0]
    ax.plot(par["k"], par["procesos"], "-o", label="procesos (multiprocessing)")
    ax.plot(par["k"], par["hilos"], "-s", label="hilos (threading)")
    ax.plot(par["k"], [v1 * k for k in par["k"]], "k:", label="escalado lineal ideal")
    ax.set_xlabel("Número de procesos / hilos")
    ax.set_ylabel("Verificaciones P-256 por segundo")
    ax.set_title(f"Verificación en paralelo ({res['meta']['cpus']} núcleos lógicos)")
    ax.set_xticks(par["k"])
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    files.append(os.path.join(FIG_DIR, "escalabilidad_paralelo.png")); fig.savefig(files[-1], dpi=130); plt.close(fig)

    # (c) Lotes
    L = res["lotes"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.3))
    a1.plot(L["n"], L["S_comprimido"], "-o", label="R comprimido (1609.2), emisores distintos")
    a1.plot(L["n"], L["S_completo"], "-s", label="R sin comprimir, emisores distintos")
    a1.plot(L["n"][:len(L["S_10_por_emisor"])], L["S_10_por_emisor"], "-^", label="10 mensajes por emisor")
    a1.plot(L["n"], L["ganancia_total"], "k--",
            label="ganancia total (Amdahl, medido + modelo)")
    a1.scatter([8], [1.7], marker="*", s=120, color="tab:red", zorder=5,
               label="Karati et al. 2012 (solo r, emisores distintos, t ≤ 8)")
    a1.scatter([64], [2.0], marker="P", s=90, color="tab:purple", zorder=5,
               label="Ed25519, lote de 64 (Bernstein et al. 2011)")
    a1.axhline(1, color="0.5", lw=0.8)
    a1.set_xscale("log", base=2)
    a1.set_xlabel("Tamaño del lote, n")
    a1.set_ylabel("Aceleración frente a verificar una a una")
    a1.set_title("Verificación por lotes ECDSA P-256 (modelo)")
    a1.grid(True, which="both", alpha=0.3)
    a1.legend(fontsize=7)
    F = L["fallos"]
    a2.plot([e * 100 for e in F["eps"]], F["coste_relativo"], "-o", color="tab:red")
    a2.axhline(1, color="k", ls="--", lw=1, label="verificación individual")
    a2.set_xscale("symlog", linthresh=0.1)
    a2.set_xlim(left=0)
    a2.set_xlabel("Firmas inválidas en el tráfico (%)")
    a2.set_ylabel("Coste por firma relativo al individual")
    a2.set_title(f"Lote de {F['n']} con búsqueda binaria de culpables")
    a2.grid(True, which="both", alpha=0.3)
    a2.legend()
    fig.tight_layout()
    files.append(os.path.join(FIG_DIR, "escalabilidad_lotes.png")); fig.savefig(files[-1], dpi=130); plt.close(fig)
    return files


if __name__ == "__main__":
    main()
