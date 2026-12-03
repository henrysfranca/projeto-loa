"""Confere se os resultados reportados batem com data/processed/tabela_final.csv.

Uso (na raiz): python src/verificar_reproducao.py
Só precisa de pandas e numpy. O erro-padrão agrupado por município é o mesmo do
statsmodels (cov_type="cluster"): média, EP e p-valor normal bilateral.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]


def media_cluster(df: pd.DataFrame, col: str) -> tuple[int, float, float, float]:
    d = df.dropna(subset=[col])
    x = d[col].to_numpy(float)
    n, m = len(x), x.mean()
    escores = pd.Series(x - m).groupby(d["id_ente"].to_numpy()).sum().to_numpy()
    g = len(escores)
    ep = math.sqrt(g / (g - 1) * (escores ** 2).sum() / n ** 2)
    p = math.erfc(abs(m / ep) / math.sqrt(2))
    return n, m, ep, p


# (cenário, coluna): (n, média, ep, p) conforme o relatório (4 casas decimais)
ESPERADO = {
    ("todos", "e_LOA"): (6952, -0.0714, 0.0106, 0.0000),
    ("todos", "d"): (5556, 0.0137, 0.0148, 0.3543),
    ("todos", "d_abs"): (5556, -0.0226, 0.0072, 0.0017),
    ("sem outliers", "e_LOA"): (6935, -0.0687, 0.0102, 0.0000),
    ("sem outliers", "d"): (5547, -0.0023, 0.0103, 0.8239),
    ("sem outliers", "d_abs"): (5547, -0.0260, 0.0069, 0.0002),
    ("sem 2020", "e_LOA"): (6298, -0.0726, 0.0107, 0.0000),
    ("sem 2020", "d"): (4920, 0.0167, 0.0158, 0.2910),
    ("sem 2020", "d_abs"): (4920, -0.0247, 0.0074, 0.0008),
    ("sem ambos", "e_LOA"): (6281, -0.0696, 0.0103, 0.0000),
    ("sem ambos", "d"): (4911, -0.0014, 0.0102, 0.8871),
    ("sem ambos", "d_abs"): (4911, -0.0284, 0.0070, 0.0000),
}


def main() -> int:
    t = pd.read_csv(RAIZ / "data" / "processed" / "tabela_final.csv")
    t["d_abs"] = t["e_LOA"].abs() - t["e_N1"].abs()
    cen = {"todos": t,
           "sem outliers": t[~t["flag_outlier"]],
           "sem 2020": t[t["ano_ref"] != 2020],
           "sem ambos": t[(~t["flag_outlier"]) & (t["ano_ref"] != 2020)]}
    falhas = 0
    checagens = [("observações no painel", len(t), 6952),
                 ("outliers sinalizados", int(t["flag_outlier"].sum()), 17),
                 ("observações com N1", int(t["e_N1"].notna().sum()), 5556)]
    for nome, obtido, esp in checagens:
        ok = obtido == esp
        falhas += not ok
        print(f"{'OK ' if ok else 'ERRO'} {nome}: {obtido} (esperado {esp})")
    for (c, col), (n, m, ep, p) in ESPERADO.items():
        on, om, oep, op = media_cluster(cen[c], col)
        ok = on == n and all(abs(round(a, 4) - b) <= 1e-4 for a, b in
                             [(om, m), (oep, ep), (op, p)])
        falhas += not ok
        print(f"{'OK ' if ok else 'ERRO'} {c:13s} {col:6s} n={on} média={om:+.4f} "
              f"ep={oep:.4f} p={op:.4f}")
    print("\nREPRODUÇÃO CONFIRMADA" if not falhas else f"\n{falhas} divergência(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
