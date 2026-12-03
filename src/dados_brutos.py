"""Acesso aos dados brutos do SICONFI, com snapshot versionado.

Por que existe: a API do SICONFI é pública (não exige chave ou senha), mas os dados
podem ser reenviados e retificados pelos municípios. Uma nova coleta pode, portanto,
devolver números diferentes dos usados nos resultados. O snapshot congela a versão
extraída na data registrada em data/raw/MANIFESTO.json.

Uso nos notebooks (a partir de notebooks/):
    sys.path.append("../src")
    from dados_brutos import carregar_bruto
    bruto = carregar_bruto(entes, anos=range(2015, 2026))
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SNAPSHOT = RAIZ / "data" / "raw" / "rreo_anexo01_snapshot.csv.gz"


def carregar_bruto(entes: pd.DataFrame, anos, snapshot: Path = SNAPSHOT,
                   cache_dir: str = "cache_siconfi", forcar_api: bool = False,
                   workers: int = 2) -> pd.DataFrame:
    """Devolve o RREO Anexo 01 bruto dos municípios e anos pedidos.

    Usa o snapshot do repositório quando ele existe. Com forcar_api=True (ou sem
    snapshot), baixa da API com cache retomável, como em pipeline_siconfi.coletar_rreo.
    """
    anos = [int(a) for a in anos]
    if Path(snapshot).exists() and not forcar_api:
        bruto = pd.read_csv(snapshot, low_memory=False)
        pedidos = {(int(c), a) for c in entes["cod_ibge"] for a in anos}
        bruto = bruto[bruto["id_ente"].isin({c for c, _ in pedidos})
                      & bruto["ano_ref"].isin(anos)].reset_index(drop=True)
        obtidos = set(map(tuple, bruto[["id_ente", "ano_ref"]].drop_duplicates().to_numpy()))
        faltam = pedidos - obtidos
        if faltam:
            raise ValueError(f"Snapshot sem {len(faltam)} pares município-ano "
                             f"(ex.: {sorted(faltam)[:3]}). Use forcar_api=True.")
        print(f"Snapshot: {len(obtidos):,} pares município-ano, {len(bruto):,} linhas "
              f"({Path(snapshot).name})")
        return bruto
    from pipeline_siconfi import coletar_rreo      # só exige 'requests' neste caso
    print("Coletando da API do SICONFI (lento; os dados podem diferir do snapshot).")
    return coletar_rreo(entes, anos, cache_dir=cache_dir, workers=workers)
