#!/usr/bin/env python3
"""
Simulador de poder e tamanho para o teste de viés da LOA em painel curto.

Pergunta que ele responde
-------------------------
Com N municípios e T anos (aqui N=663, T=8), e um viés verdadeiro conhecido
(0%, 1%, 3%...), com que frequência cada teste rejeita H0: E[ln(R/F)] = 0?

  * viés = 0  -> a taxa de rejeição é o TAMANHO do teste (deveria ficar <= alpha)
  * viés > 0  -> a taxa de rejeição é o PODER

Gerador de dados (um painel por repetição)
------------------------------------------
    e_it = mu + a_t + b_i + u_it          com e_it = ln(Y_it / F_it)
    mu   = ln(1 + viés)                   (viés positivo = LOA conservadora)
    a_t  ~ choque comum do ano, AR(1) com desvio sigma_a e persistência rho_a
    b_i  ~ viés persistente do município, N(0, sigma_b^2)
    u_it ~ ruído heterocedástico, desvio_i = sigma_u * exp(hetero*z_i - hetero^2)
    omissão: cada célula (i,t) some com prob. `miss`; com `selection` != 0 a
             chance de sumir depende do tamanho do erro (omissão informativa)

Testes comparados (todos de H0: média = 0)
------------------------------------------
  pooled       t sobre todas as N*T observações, tratadas como independentes
               (INGÊNUO: ignora o choque comum; serve de contraste)
  cluster_mun  t com erro-padrão agrupado por município (ignora o choque comum)
  im_ano       Ibragimov-Müller: t sobre as T médias anuais, t(T-1)
  wild_ano     wild cluster bootstrap por ano (pesos Rademacher, H0 imposta,
               enumeração exata das 2^T combinações de sinal quando T <= 12)

ATENÇÃO: os valores padrão de sigma_a, sigma_b, sigma_u etc. são PLACEHOLDERS.
O poder depende fortemente deles. Calibre com os seus dados (--csv ...) antes
de tirar qualquer conclusão para o artigo.

Uso
---
    python simulador_poder.py                       # padrões, ~1 min
    python simulador_poder.py --reps 500            # teste rápido
    python simulador_poder.py --csv painel.csv \\
        --id-col municipio --year-col ano --err-col erro_log

Dependências: numpy, pandas, scipy (matplotlib opcional, para o gráfico).
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

METHODS = ["pooled", "cluster_mun", "im_ano", "wild_ano"]
METHOD_LABELS = {
    "pooled": "t ingênuo (N·T obs.)",
    "cluster_mun": "t agrupado por município",
    "im_ano": "Ibragimov–Müller (t nas médias anuais)",
    "wild_ano": "wild bootstrap por ano",
}


# --------------------------------------------------------------------------
# 1. Parâmetros do gerador de dados
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Design:
    n: int = 663          # municípios
    T: int = 8            # anos
    sigma_a: float = 0.04  # desvio do choque comum anual (placeholder)
    sigma_b: float = 0.10  # desvio do viés persistente por município (placeholder)
    sigma_u: float = 0.15  # desvio base do ruído idiossincrático (placeholder)
    hetero: float = 0.5   # dispersão log do desvio do ruído entre municípios
    rho_a: float = 0.0    # persistência AR(1) do choque comum
    miss: float = 0.10    # fração de células (i,t) ausentes
    selection: float = 0.0  # >0: erros maiores têm mais chance de sumir


def simulate_panel(d: Design, bias: float, rng: np.random.Generator) -> np.ndarray:
    """Devolve matriz (n, T) de erros log com NaN nas células omitidas."""
    mu = np.log1p(bias)

    # choque comum AR(1) estacionário
    eps = rng.standard_normal(d.T)
    a = np.empty(d.T)
    a[0] = d.sigma_a * eps[0]
    innov = np.sqrt(1.0 - d.rho_a**2) * d.sigma_a
    for t in range(1, d.T):
        a[t] = d.rho_a * a[t - 1] + innov * eps[t]

    b = d.sigma_b * rng.standard_normal(d.n)
    s_i = d.sigma_u * np.exp(d.hetero * rng.standard_normal(d.n) - d.hetero**2)
    u = s_i[:, None] * rng.standard_normal((d.n, d.T))

    e = mu + a[None, :] + b[:, None] + u

    if d.miss > 0:
        z = (e - e.mean()) / e.std()
        base = np.log(d.miss / (1.0 - d.miss))
        p_drop = 1.0 / (1.0 + np.exp(-(base + d.selection * z)))
        e = np.where(rng.random(e.shape) < p_drop, np.nan, e)
    return e


# --------------------------------------------------------------------------
# 2. Testes
# --------------------------------------------------------------------------
def _tstat(x: np.ndarray) -> float:
    return x.mean() / (x.std(ddof=1) / np.sqrt(x.size))


def test_pooled(e: np.ndarray) -> float:
    x = e[~np.isnan(e)]
    return 2 * stats.t.sf(abs(_tstat(x)), x.size - 1)


def test_cluster_mun(e: np.ndarray) -> float:
    n_obs = np.sum(~np.isnan(e))
    mean = np.nansum(e) / n_obs
    s_i = np.nansum(e - mean, axis=1)          # soma dos desvios por município
    G = e.shape[0]
    var = (G / (G - 1)) * np.sum(s_i**2) / n_obs**2
    return 2 * stats.t.sf(abs(mean / np.sqrt(var)), G - 1)


def test_im(m: np.ndarray) -> float:
    """Ibragimov–Müller com os anos como grupos: t(T-1) sobre as médias anuais."""
    return 2 * stats.t.sf(abs(_tstat(m)), m.size - 1)


def make_signs(T: int, n_draws: int = 4999, seed: int = 0) -> np.ndarray:
    """Matriz de pesos Rademacher. Enumera tudo se T <= 12; senão sorteia."""
    if T <= 12:
        k = np.arange(2**T)[:, None]
        return (((k >> np.arange(T)) & 1) * 2 - 1).astype(float)
    rng = np.random.default_rng(seed)
    return rng.choice([-1.0, 1.0], size=(n_draws, T))


def test_wild(m: np.ndarray, signs: np.ndarray) -> float:
    """Wild cluster bootstrap-t por ano, com H0 imposta (resíduo = média anual)."""
    T = m.size
    t_obs = abs(_tstat(m))
    y = signs * m[None, :]
    sd = y.std(axis=1, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        t_b = np.abs(y.mean(axis=1) / (sd / np.sqrt(T)))
    t_b = t_b[np.isfinite(t_b)]
    return float(np.mean(t_b >= t_obs - 1e-12))


# --------------------------------------------------------------------------
# 3. Monte Carlo
# --------------------------------------------------------------------------
def run_scenario(d: Design, biases, reps: int, alpha: float,
                 seed: np.random.SeedSequence) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    signs = make_signs(d.T)
    rows = []
    for bias in biases:
        hits = dict.fromkeys(METHODS, 0)
        for _ in range(reps):
            e = simulate_panel(d, bias, rng)
            m = np.nanmean(e, axis=0)           # médias anuais
            p = {
                "pooled": test_pooled(e),
                "cluster_mun": test_cluster_mun(e),
                "im_ano": test_im(m),
                "wild_ano": test_wild(m, signs),
            }
            for k, v in p.items():
                hits[k] += v < alpha
        for k in METHODS:
            r = hits[k] / reps
            rows.append({"vies": bias, "metodo": k, "rejeicao": r,
                         "erro_mc": np.sqrt(r * (1 - r) / reps)})
    return pd.DataFrame(rows)


def min_detectable(df_m: pd.DataFrame, target: float = 0.8) -> float:
    """Menor viés (interpolado) com poder >= target; NaN se nenhum da grade chega lá."""
    x, y = df_m["vies"].to_numpy(), df_m["rejeicao"].to_numpy()
    if y.max() < target:
        return float("nan")
    i = int(np.argmax(y >= target))
    if i == 0:
        return float(x[0])
    return float(np.interp(target, y[i - 1:i + 1], x[i - 1:i + 1]))


# --------------------------------------------------------------------------
# 4. Calibração opcional com os dados reais
# --------------------------------------------------------------------------
def calibrate_from_panel(df: pd.DataFrame, id_col: str, year_col: str,
                         err_col: str) -> dict:
    """
    Estimativas por método dos momentos, APROXIMADAS (painel desbalanceado e
    T pequeno). Use como ordem de grandeza, e rode a simulação também com
    valores maiores e menores para ver a sensibilidade.
    """
    p = df.pivot(index=id_col, columns=year_col, values=err_col)
    v = p.to_numpy()
    mu = np.nanmean(v)
    m_t, m_i = np.nanmean(v, axis=0), np.nanmean(v, axis=1)
    resid = v - m_t[None, :] - m_i[:, None] + mu
    sigma_u = np.nanstd(resid)
    n_t = np.sum(~np.isnan(v), axis=0).mean()
    t_i = np.sum(~np.isnan(v), axis=1).mean()
    sigma_a = np.sqrt(max(np.var(m_t, ddof=1) - sigma_u**2 / n_t, 0.0))
    sigma_b = np.sqrt(max(np.var(m_i, ddof=1) - sigma_u**2 / t_i, 0.0))
    sd_i = np.nanstd(resid, axis=1)
    sd_i = sd_i[np.isfinite(sd_i) & (sd_i > 0)]
    hetero = float(np.std(np.log(sd_i)))
    rho_a = float(np.corrcoef(m_t[:-1], m_t[1:])[0, 1])   # instável com T≈8
    return {
        "n": v.shape[0], "T": v.shape[1],
        "sigma_a": float(sigma_a), "sigma_b": float(sigma_b),
        "sigma_u": float(sigma_u), "hetero": hetero,
        "miss": float(np.isnan(v).mean()),
        "rho_a_indicativo": rho_a,
    }


# --------------------------------------------------------------------------
# 5. Saída
# --------------------------------------------------------------------------
def plot_results(res: pd.DataFrame, alpha: float, path: Path) -> bool:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return False
    scen = list(res["cenario"].unique())
    fig, axes = plt.subplots(1, len(scen), figsize=(5.2 * len(scen), 4.4),
                             sharey=True, squeeze=False)
    styles = {"pooled": ":", "cluster_mun": "--", "im_ano": "-", "wild_ano": "-."}
    for ax, s in zip(axes[0], scen):
        sub = res[res["cenario"] == s]
        for k in METHODS:
            g = sub[sub["metodo"] == k]
            ax.plot(g["vies"] * 100, g["rejeicao"], styles[k], marker="o",
                    ms=3.5, label=METHOD_LABELS[k])
        ax.axhline(alpha, color="grey", lw=0.8)
        ax.axhline(0.8, color="grey", lw=0.8, ls=":")
        ax.set_title(s, fontsize=10)
        ax.set_xlabel("viés verdadeiro (%)")
        ax.set_ylim(0, 1.02)
    axes[0][0].set_ylabel("taxa de rejeição de H0 (viés = 0)")
    h, l = axes[0][0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=len(METHODS), fontsize=8.5,
               frameon=False)
    fig.suptitle("Tamanho (viés = 0) e poder dos testes de viés em painel curto",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return True


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=663)
    ap.add_argument("--T", type=int, default=8)
    ap.add_argument("--reps", type=int, default=2000)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--biases", type=float, nargs="+",
                    default=[0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.07])
    ap.add_argument("--sigma-a", type=float, default=0.04)
    ap.add_argument("--sigma-b", type=float, default=0.10)
    ap.add_argument("--sigma-u", type=float, default=0.15)
    ap.add_argument("--hetero", type=float, default=0.5)
    ap.add_argument("--miss", type=float, default=0.10)
    ap.add_argument("--selection", type=float, default=1.0,
                    help="intensidade da omissão informativa no cenário 2")
    ap.add_argument("--rho-a", type=float, default=0.5,
                    help="persistência do choque comum no cenário 3")
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--outdir", default="saida_poder")
    ap.add_argument("--csv", help="painel real (formato longo) para calibrar sigmas")
    ap.add_argument("--id-col", default="municipio")
    ap.add_argument("--year-col", default="ano")
    ap.add_argument("--err-col", default="erro_log")
    a, _ = ap.parse_known_args()  # ignora argumentos extras do Jupyter/Colab

    base = Design(n=a.n, T=a.T, sigma_a=a.sigma_a, sigma_b=a.sigma_b,
                  sigma_u=a.sigma_u, hetero=a.hetero, miss=a.miss)

    if a.csv:
        cal = calibrate_from_panel(pd.read_csv(a.csv), a.id_col, a.year_col, a.err_col)
        print("Calibração a partir dos dados (aproximada):")
        for k, v in cal.items():
            print(f"  {k:>18}: {v:.4f}" if isinstance(v, float) else f"  {k:>18}: {v}")
        base = replace(base, n=cal["n"], T=cal["T"], sigma_a=cal["sigma_a"],
                       sigma_b=cal["sigma_b"], sigma_u=cal["sigma_u"],
                       hetero=cal["hetero"], miss=cal["miss"])
        print()

    scenarios = {
        "1. Omissão aleatória, choque comum i.i.d.": base,
        "2. Omissão informativa": replace(base, selection=a.selection),
        f"3. Choque comum persistente (rho={a.rho_a})": replace(base, rho_a=a.rho_a),
    }

    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    seeds = np.random.SeedSequence(a.seed).spawn(len(scenarios))

    print(f"N={base.n}  T={base.T}  reps={a.reps}  alpha={a.alpha}")
    print(f"sigma_a={base.sigma_a:.3f}  sigma_b={base.sigma_b:.3f}  "
          f"sigma_u={base.sigma_u:.3f}  miss={base.miss:.2f}\n")

    frames = []
    for (name, d), sq in zip(scenarios.items(), seeds):
        df = run_scenario(d, a.biases, a.reps, a.alpha, sq)
        df.insert(0, "cenario", name)
        frames.append(df)
        print(f"=== {name} ===")
        tab = df.pivot(index="vies", columns="metodo", values="rejeicao")[METHODS]
        tab.index = [f"{v:.1%}" for v in tab.index]
        tab.columns = [METHOD_LABELS[c].split(" (")[0] for c in tab.columns]
        print(tab.round(3).to_string())
        for k in ("im_ano", "wild_ano"):
            mde = min_detectable(df[df["metodo"] == k])
            txt = f"{mde:.1%}" if np.isfinite(mde) else f"> {max(a.biases):.0%} (fora da grade)"
            print(f"  viés mínimo detectável (poder 80%), {METHOD_LABELS[k].split(' (')[0]}: {txt}")
        p3 = df[(df["metodo"] == "im_ano") & np.isclose(df["vies"], 0.03)]["rejeicao"]
        if len(p3) and p3.iloc[0] < 0.5:
            print("  -> poder para viés de 3% < 50%: reportar IC e descrição, "
                  "não apenas 'rejeita/não rejeita'.")
        print()

    res = pd.concat(frames, ignore_index=True)
    res.to_csv(out / "resultados_poder.csv", index=False)
    ok = plot_results(res, a.alpha, out / "curvas_poder.png")
    print(f"Resultados em {out}/resultados_poder.csv"
          + (f" e {out}/curvas_poder.png" if ok else " (matplotlib ausente: sem gráfico)"))


if __name__ == "__main__":
    main()
