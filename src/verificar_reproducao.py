"""Confere os resultados reportados: Etapa 2 (a partir de data/processed/tabela_final.csv)
e valores principais da Etapa 3 (tabelas 6, 7, 12, 13 e 15, em resultados_fase3/).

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


# ---------------- Etapa 3: tabelas do notebook 04 x valores do artigo ----------------
def checar_etapa3() -> int:
    pasta = RAIZ / "resultados_fase3"
    ler = lambda nome: pd.read_csv(pasta / f"{nome}.csv")
    falhas = total = 0

    def comparar(rotulo, linha, esperado):
        nonlocal falhas, total
        for col, (valor, casas) in esperado.items():
            total += 1
            obtido = float(linha[col])
            if abs(obtido - valor) > 0.5 * 10 ** -casas + 1e-9:
                falhas += 1
                print(f"ERRO {rotulo} {col}: {obtido:.6f} (artigo: {valor})")

    def uma(df, **filtro):
        for k, v in filtro.items():
            df = df[df[k] == v]
        if len(df) != 1:
            raise SystemExit(f"Linha não encontrada ou repetida: {filtro}")
        return df.iloc[0]

    # Tabela 7: média, p (2 dim.), p (IM), p (sinais)
    inf = ler("t_inferencia")
    cenarios = ["Todos", "Sem outliers (17)", "Sem 2020", "Sem outliers e sem 2020",
                "Sem Martins Soares 2023", "Winsorizado 1%/99%"]
    tabela7 = {
        "H1: e_LOA": [(-.0714, .040, .028, .033), (-.0687, .042, .030, .034),
                      (-.0726, .056, .042, .043), (-.0696, .060, .045, .041),
                      (-.0725, .036, .026, .029), (-.0724, .034, .024, .029)],
        "H2: d (quadrática)": [(.0137, .245, .097, .098), (-.0023, .859, .913, .922),
                               (.0167, .180, .069, .070), (-.0014, .918, .989, 1.000),
                               (.0036, .799, .659, .664), (.0102, .451, .334, .344)],
        "H2: d_abs (absoluta)": [(-.0226, .148, .178, .172), (-.0260, .112, .134, .129),
                                 (-.0247, .158, .199, .195), (-.0284, .119, .150, .141),
                                 (-.0239, .146, .174, .172), (-.0224, .173, .214, .207)],
    }
    for teste, linhas in tabela7.items():
        for cen, (m, p2, pim, pw) in zip(cenarios, linhas):
            comparar(f"T7 {teste} {cen}", uma(inf, teste=teste, cenario=cen),
                     {"media": (m, 4), "p_2way_t": (p2, 3), "p_im": (pim, 3), "p_wild": (pw, 3)})

    # Tabelas 12 e 13: validação fora da amostra
    oos = ler("t_oos")
    for mod, eqm, eam in [("LOA", .2168, .3333), ("LOA_cal", .2222, .3479),
                          ("LOA_cal_porte", .2213, .3462), ("N1", .2110, .3701),
                          ("N1_cal", .1248, .2488), ("COMB", .1396, .2848),
                          ("COMB_cal", .1251, .2616)]:
        comparar(f"T12 {mod}", uma(oos, amostra="Todos", modelo=mod),
                 {"EQM": (eqm, 4), "EAM": (eam, 4)})
    for mod, razao in [("N1", 1.05), ("N1_cal", .62)]:
        comparar(f"3.3.7 sem outliers {mod}", uma(oos, amostra="Sem outliers", modelo=mod),
                 {"razao_EQM_vs_LOA": (razao, 2)})
    anos = ler("t_oos_por_ano")
    for ano, loa, n1cal in [(2019, .2169, .1644), (2020, .1936, .1471), (2021, .1776, .1106),
                            (2022, .2073, .1278), (2023, .2971, .1366), (2024, .2194, .1002),
                            (2025, .2056, .0905)]:
        comparar(f"T13 {ano}", uma(anos, ano_ref=ano),
                 {"q_LOA": (loa, 4), "q_N1_cal": (n1cal, 4)})

    # Tabela 6: simulação de poder (IM e inversão de sinais)
    poder = ler("t_poder")
    for vies, im, wild in [(0, .052, .058), (.06, .450, .452), (.08, .678, .672), (.10, .835, .840)]:
        for metodo, v in [("im_ano", im), ("wild_ano", wild)]:
            linha = poder[(np.isclose(poder["vies"], vies)) & (poder["metodo"] == metodo)].iloc[0]
            comparar(f"T6 {vies} {metodo}", linha, {"rejeicao": (v, 3)})

    # Tabela 15: Mincer-Zarnowitz
    mz = ler("t_mz")
    for amostra, a, b in [("Todos", .845, .935), ("Sem outliers", .678, .947)]:
        comparar(f"T15 {amostra}", uma(mz, amostra=amostra), {"a": (a, 3), "b": (b, 3)})

    print(f"{'OK ' if not falhas else 'ERRO'} Etapa 3: {total - falhas} de {total} valores conferem")
    return falhas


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
    falhas += checar_etapa3()
    print("\nREPRODUÇÃO CONFIRMADA" if not falhas else f"\n{falhas} divergência(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
