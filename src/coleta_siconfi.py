"""
Coleta de dados da Etapa 2: SICONFI (RREO, Anexo 01, 6o bimestre) e IPCA (BCB SGS 433).

Uso (rode da raiz do repositório, nesta ordem):
    python coleta_siconfi.py entes    # lista de municípios da amostra
    python coleta_siconfi.py piloto   # 5 municípios x 3 anos, para inspecionar nomes de conta/coluna
    python coleta_siconfi.py coleta   # coleta completa (retomável: pode interromper e rodar de novo)
    python coleta_siconfi.py ipca     # série mensal do IPCA
    python coleta_siconfi.py parse    # monta a tabela município-ano com P e R e a matriz de cobertura

ATENÇÃO: nomes de endpoint, parâmetros e rótulos de conta/coluna devem ser conferidos
no piloto antes da coleta completa. O script não foi testado contra a API real.
"""
import json
import sys
import time
import datetime as dt
from pathlib import Path

import pandas as pd
import requests

# ----------------------------- CONFIGURAÇÃO ---------------------------------
BASE = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt"
UF = "MG"
POP_MAX = 20000                      # critério de porte (população da lista de entes)
ANOS = list(range(2013, 2026))       # 2013-2014 servem só para R(t-2); recorte final decidido pela cobertura
TIPOS = ["RREO Simplificado", "RREO"]  # tenta o simplificado; se vier vazio, tenta o RREO normal
ANEXO = "RREO-Anexo 01"
PERIODO = 6
PAUSA = 0.3                          # segundos entre chamadas
SGS_IPCA = 433                       # IPCA, variação mensal (conferir na página do SGS)

# Filtros para extrair P e R do Anexo 01 (AJUSTAR depois do piloto)
CONTA_REGEX = r"(?i)^\s*receitas?\s+tribut"
COLUNA_P_REGEX = r"(?i)previs.o inicial"
COLUNA_R_REGEX = r"(?i)at. o bimestre"

RAW = Path("data/raw")
PROC = Path("data/processed")
HOJE = dt.date.today().strftime("%Y%m%d")


# ------------------------------- UTILIDADES ---------------------------------
def get_json(url, params=None, tentativas=4):
    for i in range(tentativas):
        try:
            r = requests.get(url, params=params, timeout=60)
            if r.status_code == 200:
                return r.json()
        except (requests.RequestException, ValueError):
            pass
        time.sleep(2 ** i)
    return None


def fetch_all(endpoint, params):
    """Percorre a paginação da API (offset/hasMore). Retorna None se houver falha."""
    itens, offset = [], 0
    while True:
        d = get_json(f"{BASE}/{endpoint}", dict(params, offset=offset))
        if d is None:
            return None
        novos = d.get("items", [])
        itens += novos
        if not d.get("hasMore") or not novos:
            return itens
        offset += d.get("limit") or len(novos)


# --------------------------------- ETAPAS -----------------------------------
def cmd_entes():
    RAW.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)
    itens = fetch_all("entes", {})
    if itens is None:
        sys.exit("Falha ao baixar a lista de entes.")
    (RAW / f"entes_{HOJE}.json").write_text(json.dumps(itens, ensure_ascii=False))
    df = pd.DataFrame(itens)
    print("Colunas:", list(df.columns))
    print("Valores de esfera:", df["esfera"].unique())
    df["populacao"] = pd.to_numeric(df["populacao"], errors="coerce")
    mask = (df["uf"] == UF) & (df["esfera"] == "M")
    amostra = (df[mask & (df["populacao"] <= POP_MAX)]
               .sort_values(["cod_ibge", "exercicio"]).drop_duplicates("cod_ibge", keep="last"))
    amostra.to_csv(PROC / "amostra_entes.csv", index=False)
    print(f"Municípios de {UF}: {df[mask]['cod_ibge'].nunique()} | na amostra (<= {POP_MAX} hab.): {len(amostra)}")


def coletar(ids, anos):
    falhas = []
    for id_ente in ids:
        for ano in anos:
            alvo = RAW / "rreo" / str(ano) / f"{id_ente}.json"
            if alvo.exists():
                continue
            registro = {"id_ente": int(id_ente), "ano": ano, "tipo": None,
                        "itens": [], "extraido_em": HOJE}
            for tipo in TIPOS:
                itens = fetch_all("rreo", {
                    "an_exercicio": ano, "nr_periodo": PERIODO,
                    "co_tipo_demonstrativo": tipo, "no_anexo": ANEXO,
                    "id_ente": int(id_ente)})
                time.sleep(PAUSA)
                if itens is None:
                    falhas.append({"id_ente": id_ente, "ano": ano, "tipo": tipo})
                    registro = None
                    break
                if itens:
                    registro.update(tipo=tipo, itens=itens)
                    break
            if registro is not None:  # vazio nos dois tipos também é registrado (não é repetido)
                alvo.parent.mkdir(parents=True, exist_ok=True)
                alvo.write_text(json.dumps(registro, ensure_ascii=False))
    if falhas:
        PROC.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(falhas).to_csv(PROC / f"falhas_{HOJE}.csv", index=False)
    print(f"Concluído. Falhas de download: {len(falhas)} (rode de novo para tentar outra vez).")


def carregar_raw():
    linhas = []
    for f in (RAW / "rreo").glob("*/*.json"):
        reg = json.loads(f.read_text())
        for it in reg["itens"]:
            linhas.append({**it, "_id_ente": reg["id_ente"], "_ano": reg["ano"], "_tipo": reg["tipo"]})
    return pd.DataFrame(linhas)


def cmd_piloto():
    amostra = pd.read_csv(PROC / "amostra_entes.csv")
    ids = amostra["cod_ibge"].sample(5, random_state=42).tolist()
    coletar(ids, [2021, 2022, 2023])
    df = carregar_raw()
    if df.empty:
        sys.exit("Piloto sem dados: confira nome do anexo, tipo de demonstrativo e parâmetros.")
    print("Tipos retornados:", df["_tipo"].value_counts().to_dict())
    print("\nColunas (campo 'coluna'):\n", df["coluna"].unique())
    trib = df[df["conta"].str.contains("tribut", case=False, na=False)]
    print("\nContas com 'tribut':\n", trib[["cod_conta", "conta"]].drop_duplicates().to_string())
    print("\n>> Ajuste CONTA_REGEX, COLUNA_P_REGEX e COLUNA_R_REGEX no topo do script.")


def cmd_coleta():
    amostra = pd.read_csv(PROC / "amostra_entes.csv")
    coletar(amostra["cod_ibge"].tolist(), ANOS)


def cmd_ipca():
    RAW.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)
    url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{SGS_IPCA}/dados"
    d = get_json(url, {"formato": "json", "dataInicial": "01/01/2012",
                       "dataFinal": dt.date.today().strftime("%d/%m/%Y")})
    if d is None:
        sys.exit("Falha ao baixar o IPCA.")
    (RAW / f"ipca_sgs{SGS_IPCA}_{HOJE}.json").write_text(json.dumps(d))
    df = pd.DataFrame(d)
    df["data"] = pd.to_datetime(df["data"], dayfirst=True)
    df["valor"] = df["valor"].astype(float)
    df.to_csv(PROC / "ipca_mensal.csv", index=False)
    print(df.tail())


def cmd_parse():
    df = carregar_raw()
    if df.empty:
        sys.exit("Sem dados brutos.")
    df = df[df["conta"].str.contains(CONTA_REGEX, na=False, regex=True)]
    p = df[df["coluna"].str.contains(COLUNA_P_REGEX, na=False, regex=True)]
    r = df[df["coluna"].str.contains(COLUNA_R_REGEX, na=False, regex=True)]
    for nome, parte in [("P", p), ("R", r)]:
        dup = parte.duplicated(["_id_ente", "_ano"], keep=False).sum()
        if dup:
            print(f"ATENÇÃO: {dup} linhas duplicadas para {nome}; refine CONTA_REGEX/COLUNA_*_REGEX.")
    chave = ["_id_ente", "_ano"]
    painel = (p.drop_duplicates(chave)[chave + ["_tipo", "valor"]].rename(columns={"valor": "P"})
              .merge(r.drop_duplicates(chave)[chave + ["valor"]].rename(columns={"valor": "R"}),
                     on=chave, how="outer")
              .rename(columns={"_id_ente": "cod_ibge", "_ano": "ano", "_tipo": "tipo_demonstrativo"}))
    painel.to_csv(PROC / "painel_bruto.csv", index=False)
    cob = (painel.assign(ok=painel["P"].notna() & painel["R"].notna())
           .pivot_table(index="cod_ibge", columns="ano", values="ok", aggfunc="max"))
    cob.to_csv(PROC / "cobertura_municipio_ano.csv")
    print("Municípios com P e R, por ano:\n", cob.sum().to_string())


COMANDOS = {"entes": cmd_entes, "piloto": cmd_piloto, "coleta": cmd_coleta,
            "ipca": cmd_ipca, "parse": cmd_parse}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMANDOS:
        sys.exit(__doc__)
    COMANDOS[sys.argv[1]]()
