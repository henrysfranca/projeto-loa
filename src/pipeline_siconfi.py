#!/usr/bin/env python3
"""
Pipeline: SICONFI (RREO) -> painel de erros da LOA -> testes de viés.

Requer simulador_poder.py na mesma pasta (reaproveita os testes e a calibração).
Dependências: numpy, pandas, scipy, requests.

Fluxo (cada passo é uma função; no Colab, rode uma por célula)
--------------------------------------------------------------
    from pipeline_siconfi import *

    entes  = listar_municipios(uf="MG", pop_max=None)         # 1. quem entra
    bruto  = coletar_rreo(entes, anos=range(2015, 2025))      # 2. baixa (com cache)
    por_ano, por_tent = tabela_entrega(bruto)                 # 3. quem entregou
    inspecionar(bruto)                                        # 4. ver contas/colunas
    ipca   = ipca_anual(2013, 2024)                           # 5. deflator (opcional)
    painel = montar_painel(bruto, ipca=ipca)                  # 6. erros por município-ano
    res, anual = testar(painel, "e_F", anos=range(2017, 2025))# 7. teste de viés (H1)
    res2, _ = testar(painel, "d", anos=range(2017, 2025))     # 8. igualdade de perda (H2)
    poder_calibrado(painel, "e_F")                            # 9. poder com os SEUS dados

Definição dos erros (confira com a sua proposta)
------------------------------------------------
    P_it  = previsão INICIAL da receita (LOA) do ano t
    R_it  = receita realizada acumulada até o fim do ano t (6º bimestre)
    e_F   = ln(R / P)                  > 0: LOA conservadora (subestimou)
    G_it  = R_{i,t-lag} * (1+pi_{t-lag+1}) * ... * (1+pi_t)   (regra ingênua)
    e_G   = ln(R / G)
    d     = e_F^2 - e_G^2              > 0: a regra ingênua errou menos que a LOA

ATENÇÃO: a regra G acima é uma versão genérica. Troque pela regra exata da sua
proposta (e confira se ela usaria só informação disponível na data da LOA).
"""
from __future__ import annotations

import re
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from scipy import stats

import simulador_poder as sp

BASE = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt"

# (co_tipo_demonstrativo, no_anexo, nr_periodo), tentadas nesta ordem; a primeira
# que devolver dados vence. A 2ª e a 3ª são PALPITES para municípios de <50 mil hab.
# que publicam por semestre: confirme na documentação/consulta manual e ajuste.
TENTATIVAS = [
    ("RREO", "RREO-Anexo 01", 6),
    ("RREO Simplificado", "RREO-Anexo 01", 6),
    ("RREO Simplificado", "RREO-Anexo 01", 2),
]

# Filtros (aplicados a texto sem acento e em maiúsculas). CONFIRA com inspecionar().
RE_LINHA = r"^IMPOSTOS, TAXAS E CONTRIBUICOES DE MELHORIA"
RE_COL_PREVISAO = r"PREVISAO INICIAL"
RE_COL_REALIZADA = r"^ATE O BIMESTRE"


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------
def _norm(s) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s.upper()).strip()


def _get_paginado(path: str, params: dict, tries: int = 5) -> list[dict]:
    """GET na API do SICONFI seguindo a paginação ORDS (hasMore/offset)."""
    itens, offset = [], 0
    while True:
        js = None
        for k in range(tries):
            try:
                r = requests.get(f"{BASE}/{path}", params={**params, "offset": offset},
                                 timeout=60)
                r.raise_for_status()
                js = r.json()
                break
            except (requests.RequestException, ValueError):
                if k == tries - 1:
                    raise
                time.sleep(2**k)
        pagina = js.get("items", [])
        itens += pagina
        if not js.get("hasMore") or not pagina:
            return itens
        offset += len(pagina)


# --------------------------------------------------------------------------
# 1-3. Coleta
# --------------------------------------------------------------------------
def listar_municipios(uf: str | None = None, pop_max: int | None = None,
                      pop_min: int | None = None) -> pd.DataFrame:
    """Lista de municípios (esfera M) do cadastro de entes do SICONFI.
    Replique aqui o critério de recorte dos seus 663 municípios."""
    df = pd.DataFrame(_get_paginado("entes", {}))
    precisa = {"cod_ibge", "ente", "uf", "populacao", "esfera"}
    if not precisa <= set(df.columns):
        raise KeyError(f"Colunas inesperadas em /entes: {list(df.columns)}")
    df = df[df["esfera"] == "M"].copy()
    df["populacao"] = pd.to_numeric(df["populacao"], errors="coerce")
    if uf:
        df = df[df["uf"] == uf]
    if pop_max:
        df = df[df["populacao"] <= pop_max]
    if pop_min:
        df = df[df["populacao"] >= pop_min]
    return df[["cod_ibge", "ente", "uf", "populacao"]].reset_index(drop=True)


def _baixar(cod: int, ano: int, cache: Path) -> pd.DataFrame:
    f = cache / f"{cod}_{ano}.csv.gz"
    if f.exists():
        return pd.read_csv(f)
    df = None
    for tipo, anexo, per in TENTATIVAS:
        itens = _get_paginado("rreo", dict(an_exercicio=ano, nr_periodo=per,
                                           co_tipo_demonstrativo=tipo, no_anexo=anexo,
                                           id_ente=cod))
        if itens:
            df = pd.DataFrame(itens)
            df["tentativa"] = f"{tipo}|{anexo}|{per}"
            break
    if df is None:                       # nada encontrado: registra a ausência
        df = pd.DataFrame({"tentativa": [None]})
    df["id_ente"], df["ano_ref"] = cod, ano
    df.to_csv(f, index=False, compression="gzip")
    return df


def coletar_rreo(entes: pd.DataFrame, anos, cache_dir: str = "cache_siconfi",
                 workers: int = 4) -> pd.DataFrame:
    """Baixa o RREO Anexo 01 de cada município-ano. Retomável: o que já foi baixado
    fica em cache_dir e não é pedido de novo. Pedidos que falham são relatados;
    rode de novo para tentar só os faltantes."""
    cache = Path(cache_dir)
    cache.mkdir(exist_ok=True)
    jobs = [(int(c), int(a)) for c in entes["cod_ibge"] for a in anos]
    saida, falhas = [], []
    with ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(_baixar, c, a, cache): (c, a) for c, a in jobs}
        for i, fu in enumerate(as_completed(futs), 1):
            try:
                saida.append(fu.result())
            except Exception as e:                       # noqa: BLE001
                falhas.append((futs[fu], repr(e)[:80]))
            if i % 200 == 0:
                print(f"  {i}/{len(jobs)} pedidos")
    if falhas:
        print(f"ATENÇÃO: {len(falhas)} pedidos falharam (rode de novo). Ex.: {falhas[:3]}")
    return pd.concat(saida, ignore_index=True)


def tabela_entrega(bruto: pd.DataFrame):
    """Quem entregou, por ano e por tipo de relatório que funcionou (insumo da
    análise de seleção/omissão)."""
    b = bruto.drop_duplicates(["id_ente", "ano_ref"]).copy()
    b["entregou"] = b["tentativa"].notna()
    por_ano = b.groupby("ano_ref")["entregou"].agg(entregaram="sum", total="count")
    por_ano["pct"] = (por_ano["entregaram"] / por_ano["total"]).round(3)
    por_tent = b.groupby(["ano_ref", "tentativa"]).size().unstack(fill_value=0)
    return por_ano, por_tent


def inspecionar(bruto: pd.DataFrame, id_ente: int | None = None,
                ano: int | None = None) -> pd.DataFrame:
    """Mostra as combinações (conta, coluna) de um município-ano, para você definir
    RE_LINHA, RE_COL_PREVISAO e RE_COL_REALIZADA."""
    d = bruto.dropna(subset=["conta"])
    id_ente = id_ente or d["id_ente"].iloc[0]
    ano = ano or d.loc[d["id_ente"] == id_ente, "ano_ref"].max()
    t = d[(d["id_ente"] == id_ente) & (d["ano_ref"] == ano)]
    t = t[["conta", "coluna", "valor"]].drop_duplicates(["conta", "coluna"])
    with pd.option_context("display.max_rows", 200, "display.max_colwidth", 70):
        print(f"Município {id_ente}, ano {ano}:")
        print(t.to_string(index=False))
    return t


# --------------------------------------------------------------------------
# 5-6. Deflator e montagem do painel
# --------------------------------------------------------------------------
def ipca_anual(ano_ini: int, ano_fim: int) -> pd.Series:
    """IPCA acumulado por ano (decimal), a partir da série 433 do SGS/Banco Central."""
    r = requests.get("https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados",
                     params={"formato": "json", "dataInicial": f"01/01/{ano_ini}",
                             "dataFinal": f"31/12/{ano_fim}"}, timeout=60)
    r.raise_for_status()
    s = pd.DataFrame(r.json())
    s["data"] = pd.to_datetime(s["data"], dayfirst=True)
    s["valor"] = s["valor"].astype(float) / 100
    return s.groupby(s["data"].dt.year)["valor"].apply(lambda v: (1 + v).prod() - 1)


def _um_valor(sub: pd.DataFrame, nome: str) -> pd.Series:
    if sub.empty:
        raise ValueError(f"Nenhuma linha casou para {nome}. Use inspecionar() e "
                         "ajuste as expressões regulares.")
    dup = sub.groupby(["id_ente", "ano_ref"]).size()
    if (dup > 1).any():
        pares = sub[["conta", "coluna"]].drop_duplicates().to_string(index=False)
        raise ValueError(f"Mais de um valor por município-ano para {nome}. "
                         f"Refine o filtro. Combinações encontradas:\n{pares}")
    return sub.set_index(["id_ente", "ano_ref"])["valor"].astype(float).rename(nome)


def montar_painel(bruto: pd.DataFrame, ipca: pd.Series | None = None, lag: int = 2,
                  re_linha: str = RE_LINHA, re_prev: str = RE_COL_PREVISAO,
                  re_real: str = RE_COL_REALIZADA) -> pd.DataFrame:
    """Uma linha por município-ano com P, R, e_F e (se houver ipca) G, e_G, d."""
    d = bruto.dropna(subset=["conta", "coluna"]).copy()
    d["_c"], d["_k"] = d["conta"].map(_norm), d["coluna"].map(_norm)
    lin = d[d["_c"].str.contains(re_linha, regex=True)]
    prev = lin[lin["_k"].str.contains(re_prev, regex=True)]
    real = lin[lin["_k"].str.contains(re_real, regex=True)]
    p = pd.concat([_um_valor(prev, "P"), _um_valor(real, "R")], axis=1).reset_index()
    p = p[(p["P"] > 0) & (p["R"] > 0)].copy()      # log exige valores positivos
    p["e_F"] = np.log(p["R"] / p["P"])

    if ipca is not None:
        base = p[["id_ente", "ano_ref", "R"]].copy()
        base["ano_ref"] += lag
        base = base.rename(columns={"R": "R_lag"})
        p = p.merge(base, on=["id_ente", "ano_ref"], how="left")
        fator = {t: np.prod([1 + ipca[k] for k in range(t - lag + 1, t + 1)])
                 for t in p["ano_ref"].unique()
                 if all(k in ipca.index for k in range(t - lag + 1, t + 1))}
        p["G"] = p["R_lag"] * p["ano_ref"].map(fator)
        p["e_G"] = np.log(p["R"] / p["G"])
        p["d"] = p["e_F"] ** 2 - p["e_G"] ** 2
    return p


# --------------------------------------------------------------------------
# 7-9. Testes sobre o painel real
# --------------------------------------------------------------------------
def testar(painel: pd.DataFrame, col: str = "e_F", anos=None, alpha: float = 0.05):
    """H0: média de `col` = 0. Para col='e_F' é o teste de viés (H1); para col='d'
    é a igualdade de perda esperada LOA x regra ingênua (H2, com perda quadrática).
    Os testes que valem são im_ano e wild_ano (inferência sobre as médias anuais);
    os 'ingênuos' ficam só como contraste (ignoram o choque comum do ano)."""
    p = painel if anos is None else painel[painel["ano_ref"].isin(list(anos))]
    M = p.pivot(index="id_ente", columns="ano_ref", values=col).sort_index(axis=1)
    e = M.to_numpy(float)
    ok = ~np.isnan(e)
    m = np.nanmean(e, axis=0)
    T = m.size
    media, ep = m.mean(), m.std(ddof=1) / np.sqrt(T)
    tc = stats.t.ppf(1 - alpha / 2, T - 1)
    res = {
        "T_anos": T, "municipios": int(ok.any(axis=1).sum()), "obs": int(ok.sum()),
        "media": media, "ic_inf": media - tc * ep, "ic_sup": media + tc * ep,
        "p_im_ano": sp.test_im(m), "p_wild_ano": sp.test_wild(m, sp.make_signs(T)),
        "p_ingenuo_pooled": sp.test_pooled(e),
        "p_ingenuo_cluster_mun": sp.test_cluster_mun(e),
    }
    anual = pd.DataFrame({"ano": M.columns, "n_obs": ok.sum(axis=0), "media": m})

    print(f"\n=== Teste de H0: média de '{col}' = 0 ===")
    print(f"{res['municipios']} municípios, {T} anos, {res['obs']} observações")
    pct = f"  (≈ {np.expm1(media):+.1%} em R/P)" if col.startswith("e_") else ""
    print(f"média = {media:.4f}{pct}   "
          f"IC {1 - alpha:.0%}: [{res['ic_inf']:.4f}, {res['ic_sup']:.4f}]")
    print(f"p (Ibragimov–Müller, anos como grupos) = {res['p_im_ano']:.4f}")
    print(f"p (wild bootstrap por ano)              = {res['p_wild_ano']:.4f}")
    print(f"[contraste, NÃO usar] p ingênuo = {res['p_ingenuo_pooled']:.4g}; "
          f"p agrupado por município = {res['p_ingenuo_cluster_mun']:.4g}")
    print(anual.round(4).to_string(index=False))
    return res, anual


def poder_calibrado(painel: pd.DataFrame, col: str = "e_F",
                    biases=(0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.07),
                    reps: int = 500, anos=None) -> pd.DataFrame:
    """Calibra os desvios (σ_a, σ_b, σ_u...) com o painel real e roda o simulador de
    poder. Diz o que o teste de `testar` consegue ou não detectar com ESTES dados."""
    p = painel if anos is None else painel[painel["ano_ref"].isin(list(anos))]
    longo = p[["id_ente", "ano_ref", col]].dropna().rename(columns={col: "erro"})
    cal = sp.calibrate_from_panel(longo, "id_ente", "ano_ref", "erro")
    print("Calibração:", {k: round(v, 4) if isinstance(v, float) else v
                          for k, v in cal.items()})
    d = sp.Design(n=cal["n"], T=cal["T"], sigma_a=cal["sigma_a"], sigma_b=cal["sigma_b"],
                  sigma_u=cal["sigma_u"], hetero=cal["hetero"], miss=cal["miss"])
    df = sp.run_scenario(d, list(biases), reps, 0.05, np.random.SeedSequence(1))
    tab = df[df["metodo"].isin(["im_ano", "wild_ano"])].pivot(
        index="vies", columns="metodo", values="rejeicao")
    print(tab.round(3).to_string())
    for k in ("im_ano", "wild_ano"):
        mde = sp.min_detectable(df[df["metodo"] == k])
        print(f"viés mínimo detectável (poder 80%), {k}: "
              f"{mde:.1%}" if np.isfinite(mde) else f"{k}: fora da grade")
    return df
