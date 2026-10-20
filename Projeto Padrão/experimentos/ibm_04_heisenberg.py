#!/usr/bin/env python
"""
Experimento IBM-04 — Teste da hipotese/limite de Heisenberg no IBM Quantum.

HIPOTESE TESTADA
    Em metrologia quantica, um estado emaranhado GHZ de N qubits acumula fase
    N vezes mais rapido que um estado produto. Isso faz a precisao de estimacao
    de fase escalar como 1/N (limite de Heisenberg) em vez de 1/sqrt(N)
    (limite quantico padrao, SQL).

PREDICAO TEORICA (estado GHZ)
    Estado: (|0..0> + e^{i*N*phi}|1..1>)/sqrt(2)
    Apos H em todos os qubits:
        P(0..0) = (2/2^N) * (1 + cos(N*phi))
    -> a frequencia da franja e N (nao 1). Esse N e a assinatura de Heisenberg.
    Fisher information: F = N^2  =>  delta_phi = 1/N

PREDICAO PARA ESTADO PRODUTO (|+>^N)
    P(0..0) = cos^(2N)(phi/2)
    Fisher information: F = N  =>  delta_phi = 1/sqrt(N)  (SQL)

METODO
    1. Preparar GHZ e estado produto para N = 2,3,4.
    2. Varrer phi e medir P(0..0) no simulador (ideal) e no hardware IBM.
    3. Ajustar P = A*cos(k*phi) + B e comparar k ajustado com N.
    4. Calcular a informacao de Fisher a partir da distribuicao medida.
    5. Veredito: k ~ N => Heisenberg confirmado; k ~ 1 => apenas SQL.

Token: $env:IBM_QUANTUM_TOKEN

Uso:
    python ibm_04_heisenberg.py                  # so simulador
    python ibm_04_heisenberg.py --enviar         # inclui hardware
"""
import os
import sys
import json
import time
import platform
import argparse
from datetime import datetime, timezone

import numpy as np
from scipy.optimize import curve_fit
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

SHOTS_PADRAO = 4096
N_PONTOS_PHI = 32


# ------------------------------------------------------------ circuitos
def build_ghz_ramsey(n, phi):
    """GHZ + fase global phi em cada qubit + H final. Frequencia esperada: N."""
    qc = QuantumCircuit(n, n)
    qc.h(0)
    for i in range(n - 1):
        qc.cx(i, i + 1)
    # fase acumula N*phi no ramo |1..1>
    for i in range(n):
        qc.rz(phi, i)
    for i in range(n):
        qc.h(i)
    qc.measure(range(n), range(n))
    return qc


def build_produto_ramsey(n, phi):
    """Estado produto |+>^n + fase phi + H. Referencia SQL."""
    qc = QuantumCircuit(n, n)
    for i in range(n):
        qc.h(i)
    for i in range(n):
        qc.rz(phi, i)
    for i in range(n):
        qc.h(i)
    qc.measure(range(n), range(n))
    return qc


# ------------------------------------------------------------ metricas
def p_zeros(counts, n):
    """Probabilidade de medir 0 em todos os n qubits."""
    total = sum(counts.values())
    if total == 0:
        return float("nan")
    return counts.get("0" * n, 0) / total


def fisher_information(probs_phi, phis):
    """Fisher information numerica a partir de P(0..0)(phi).

    F = sum_phi (dP/dphi)^2 / P  (aproximacao pelo binario 0..0 vs resto).
    Subestima o valor absoluto, mas preserva o escalonamento N^2 vs N.
    """
    d = np.gradient(probs_phi, phis)
    p = np.clip(probs_phi, 1e-6, 1 - 1e-6)
    return float(np.sum(d ** 2 / p))


def fft_k(phis, probs):
    """Estimativa de frequencia k por FFT (cross-check do ajuste).

    Com phi varrendo [0, 2*pi) e N pontos, a resolucao em k e exatamente 1,
    o que permite distinguir k=3 de k=4. Para k = N a resolucao e suficiente
    ate N ~ N_pontos/2.
    """
    p = np.asarray(probs, dtype=float)
    p = p - p.mean()
    if len(p) < 4:
        return float("nan")
    mag = np.abs(np.fft.rfft(p))
    freqs = np.fft.rfftfreq(len(p), d=float(phis[1] - phis[0]))
    k_axis = freqs * 2 * np.pi
    if len(mag) <= 1:
        return float("nan")
    idx = int(np.argmax(mag[1:]) + 1)
    return float(k_axis[idx])


def fit_frequencia(phis, probs):
    """Ajusta P = A*cos(k*phi) + B com multi-start e retorna k, A, B, visibilidade.

    Multi-start e necessario porque a amplitude do sinal GHZ decai como 2/2^N:
    para N=4 a amplitude e 0.125 e um chute inicial unico converge para um
    minimo local errado (foi o que aconteceu na primeira versao).
    """
    probs = np.asarray(probs, dtype=float)

    def modelo(phi, A, k, B):
        return A * np.cos(k * phi) + B

    melhor = None
    for k0 in np.arange(0.4, 10.0, 0.2):
        try:
            popt, _ = curve_fit(
                modelo, phis, probs, p0=[0.35, float(k0), 0.35],
                bounds=([-0.6, 0.1, -0.6], [1.6, 12.0, 1.6]), maxfev=20000,
            )
            rss = float(np.sum((modelo(phis, *popt) - probs) ** 2))
            if melhor is None or rss < melhor[0]:
                melhor = (rss, popt)
        except Exception:
            continue

    if melhor is None:
        return {"erro": "fit falhou em todos os chutes iniciais"}

    rss, (A, k, B) = melhor
    denom = abs(A) + abs(B)
    visibilidade = (2 * abs(A)) / denom if denom > 1e-9 else 0.0
    return {
        "A": float(A),
        "k": float(k),
        "B": float(B),
        "visibilidade": float(min(visibilidade, 1.0)),
        "rss": rss,
        "fft_k": fft_k(phis, probs),
    }


# ------------------------------------------------------------ simulador
def rodar_simulador(n, phis, shots):
    """Executa GHZ e produto no Aer ideal."""
    sim = AerSimulator()
    pm = generate_preset_pass_manager(1, sim)

    def medir(builder):
        ps = []
        for phi in phis:
            qc = builder(n, phi)
            isa = pm.run(qc)
            res = sim.run(isa, shots=shots).result()
            ps.append(p_zeros(res.get_counts(), n))
        return ps

    return medir(build_ghz_ramsey), medir(build_produto_ramsey)


# ------------------------------------------------------------ hardware
def rodar_hardware(n, phis, shots, backend):
    """Executa GHZ e produto no hardware IBM real, um job por variante."""
    from qiskit_ibm_runtime import SamplerV2 as Sampler

    pm = generate_preset_pass_manager(1, backend)
    sampler = Sampler(mode=backend)

    def medir(builder):
        pubs = []
        for phi in phis:
            qc = builder(n, phi)
            pubs.append(pm.run(qc))
        job = sampler.run(pubs, shots=shots)
        print(f"    job={job.job_id()} (n={n}, {len(phis)} circuitos)")
        res = job.result()
        return [p_zeros(res[i].data.meas.get_counts(), n) for i in range(len(phis))]

    p_ghz = medir(build_ghz_ramsey)
    p_prod = medir(build_produto_ramsey)
    return p_ghz, p_prod


# ------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tamanhos", type=str, default="2,3,4")
    ap.add_argument("--shots", type=int, default=SHOTS_PADRAO)
    ap.add_argument("--backend", type=str, default="auto")
    ap.add_argument("--enviar", action="store_true")
    args = ap.parse_args()

    tamanhos = [int(x) for x in args.tamanhos.split(",")]
    # varredura em [0, 2*pi) da resolucao inteira em k (FFT e ajuste)
    phis = np.linspace(0, 2 * np.pi, N_PONTOS_PHI, endpoint=False)

    print("=" * 68)
    print("EXPERIMENTO IBM-04 — Limite de Heisenberg (metrologia quantica)")
    print("=" * 68)
    print(f"Tamanhos: {tamanhos}  |  pontos de phi: {len(phis)}  |  shots: {args.shots}")
    print("Previsao: GHZ -> frequencia k = N (Heisenberg) | produto -> k = 1 (SQL)")

    backend_obj = None
    if args.enviar:
        from qiskit_ibm_runtime import QiskitRuntimeService
        token = os.environ.get("IBM_QUANTUM_TOKEN", "").strip()
        if not token:
            print("ERRO: IBM_QUANTUM_TOKEN nao definido")
            return 1
        svc = QiskitRuntimeService(channel="ibm_quantum_platform", token=token)
        if args.backend == "auto":
            backend_obj = svc.least_busy(operational=True, simulator=False)
        else:
            backend_obj = svc.backend(args.backend)
        print(f"Backend: {backend_obj.name} (qubits={backend_obj.num_qubits}, "
              f"fila={backend_obj.status().pending_jobs})")

    resultados = []

    for n in tamanhos:
        print(f"\n{'='*68}")
        print(f"[n={n}]")
        entrada = {"n": n, "phis": [round(float(p), 4) for p in phis]}

        # --- simulador ideal
        t0 = time.time()
        p_ghz_sim, p_prod_sim = rodar_simulador(n, phis, args.shots)
        print(f"  simulador: {time.time()-t0:.1f}s")

        fit_ghz_sim = fit_frequencia(phis, p_ghz_sim)
        fit_prod_sim = fit_frequencia(phis, p_prod_sim)
        entrada["simulador"] = {
            "ghz_p0": [round(float(x), 4) for x in p_ghz_sim],
            "produto_p0": [round(float(x), 4) for x in p_prod_sim],
            "ghz_fit": fit_ghz_sim,
            "produto_fit": fit_prod_sim,
            "ghz_fisher": round(fisher_information(np.array(p_ghz_sim), phis), 4),
            "produto_fisher": round(fisher_information(np.array(p_prod_sim), phis), 4),
        }
        print(f"  GHZ     k_ajustado={fit_ghz_sim.get('k', float('nan')):.3f} "
              f"(esperado {n})  visibilidade={fit_ghz_sim.get('visibilidade', 0):.3f}")
        print(f"  Produto k_ajustado={fit_prod_sim.get('k', float('nan')):.3f} "
              f"(esperado 1)  visibilidade={fit_prod_sim.get('visibilidade', 0):.3f}")

        # --- hardware real
        if args.enviar:
            try:
                p_ghz_hw, p_prod_hw = rodar_hardware(n, phis, args.shots, backend_obj)
                fit_ghz_hw = fit_frequencia(phis, p_ghz_hw)
                fit_prod_hw = fit_frequencia(phis, p_prod_hw)
                entrada["hardware"] = {
                    "backend": backend_obj.name,
                    "ghz_p0": [round(float(x), 4) for x in p_ghz_hw],
                    "produto_p0": [round(float(x), 4) for x in p_prod_hw],
                    "ghz_fit": fit_ghz_hw,
                    "produto_fit": fit_prod_hw,
                    "ghz_fisher": round(fisher_information(np.array(p_ghz_hw), phis), 4),
                    "produto_fisher": round(fisher_information(np.array(p_prod_hw), phis), 4),
                }
                print(f"  HW GHZ     k={fit_ghz_hw.get('k', float('nan')):.3f} "
                      f"visibilidade={fit_ghz_hw.get('visibilidade', 0):.3f}")
                print(f"  HW Produto k={fit_prod_hw.get('k', float('nan')):.3f} "
                      f"visibilidade={fit_prod_hw.get('visibilidade', 0):.3f}")
            except Exception as e:
                entrada["hardware_erro"] = f"{type(e).__name__}: {e}"
                print(f"  ERRO hardware: {type(e).__name__}: {e}")

        resultados.append(entrada)

    # ---------------------------------------------------- veredito
    print(f"\n{'='*68}")
    print("VEREDITO — assinatura de Heisenberg")
    print("=" * 68)
    print(f"{'n':>3} {'GHZ k (sim)':>13} {'GHZ k (hw)':>12} {'N':>4} {'k/N':>8} {'Heisenberg?':>13}")
    print("-" * 60)

    checks = []
    for r in resultados:
        n = r["n"]
        k_sim = r["simulador"]["ghz_fit"].get("k", float("nan"))
        k_hw = r.get("hardware", {}).get("ghz_fit", {}).get("k", float("nan"))
        k_ref = k_hw if not np.isnan(k_hw) else k_sim
        heisenberg = abs(k_ref - n) < abs(k_ref - 1)
        razao = k_ref / n if n else float("nan")
        print(f"{n:>3} {k_sim:>13.3f} {k_hw:>12.3f} {n:>4} {razao:>8.3f} "
              f"{'SIM' if heisenberg else 'NAO':>13}")
        checks.append((f"n={n}: frequencia GHZ mais perto de N que de 1", heisenberg))

    falhas = [c for c, ok in checks if not ok]
    veredito = "PASS" if not falhas else "PARTIAL"

    print(f"\nVEREDITO GERAL: {veredito}")
    for c, ok in checks:
        print(f"  [{'OK  ' if ok else 'FALHA'}] {c}")

    # ---------------------------------------------------- gravar
    destino = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "ibm_04_heisenberg_metrics.json")
    out = {
        "experimento": "IBM-04 Limite de Heisenberg",
        "ambiente": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        },
        "desenho": {
            "estado": "GHZ (|0..0> + |1..1>)/sqrt(2)",
            "fase": "phi aplicada em cada qubit -> acumula N*phi",
            "medida": "H em todos + P(0..0)",
            "previsao_ghz": "P = (2/2^N)(1 + cos(N*phi)) -> frequencia k = N (Heisenberg)",
            "previsao_produto": "P = cos^(2N)(phi/2) -> Fisher N (SQL, 1/sqrt(N))",
            "n_pontos_phi": len(phis),
            "phi_max": "2*pi",
        },
        "tamanhos": tamanhos,
        "shots": args.shots,
        "resultados": resultados,
        "veredito": veredito,
        "checks": [{"check": c, "ok": ok} for c, ok in checks],
    }
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(f"\nmetricas gravadas em: {destino}")

    return 0 if veredito == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())