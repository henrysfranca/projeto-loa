"""Empacota o cache do SICONFI em um único arquivo versionável, com manifesto.

Uso (na raiz do repositório, na máquina onde a coleta foi feita):
    python src/empacotar_bruto.py --data-extracao 2026-11-20

Lê notebooks/cache_siconfi/*.csv.gz (um arquivo por município-ano), junta tudo em
data/raw/rreo_anexo01_snapshot.csv.gz e grava data/raw/MANIFESTO.json com contagens,
hash SHA-256 e versões. O conteúdo é a resposta da API como foi baixada, mais as colunas
id_ente, ano_ref e tentativa, acrescentadas pelo pipeline de coleta. Nada foi editado.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

RAIZ = Path(__file__).resolve().parents[1]
ENDPOINT = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo"
TENTATIVAS = ["RREO|RREO-Anexo 01|6", "RREO Simplificado|RREO-Anexo 01|6",
              "RREO Simplificado|RREO-Anexo 01|2"]


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(RAIZ / "notebooks" / "cache_siconfi"))
    ap.add_argument("--saida", default=str(RAIZ / "data" / "raw" / "rreo_anexo01_snapshot.csv.gz"))
    ap.add_argument("--data-extracao", required=True, help="AAAA-MM-DD, data da coleta")
    ap.add_argument("--esperado", type=int, default=7293, help="municípios x anos (663 x 11)")
    a = ap.parse_args()

    arquivos = sorted(Path(a.cache).glob("*.csv.gz"))
    if not arquivos:
        raise SystemExit(f"Nenhum arquivo em {a.cache}")
    df = pd.concat((pd.read_csv(f, low_memory=False) for f in arquivos), ignore_index=True)
    df = df.sort_values(["id_ente", "ano_ref"], kind="stable").reset_index(drop=True)
    pares = df[["id_ente", "ano_ref"]].drop_duplicates().shape[0]
    if pares != a.esperado:
        print(f"ATENÇÃO: {pares} pares município-ano; o esperado era {a.esperado}.")

    saida = Path(a.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(saida, index=False, compression={"method": "gzip", "compresslevel": 9, "mtime": 0})

    manifesto = {
        "descricao": "Resposta bruta da API do SICONFI (RREO Anexo 01) para 663 municípios de MG com "
                     "até 20.000 hab., 2015 a 2025, sem edição, mais id_ente, ano_ref e tentativa.",
        "data_extracao": a.data_extracao,
        "endpoint": ENDPOINT,
        "autenticacao": "nenhuma (API pública)",
        "tentativas_na_ordem": TENTATIVAS,
        "arquivos_de_cache": len(arquivos),
        "pares_municipio_ano": int(pares),
        "linhas": int(len(df)),
        "arquivo": saida.name,
        "tamanho_mb": round(saida.stat().st_size / 1e6, 1),
        "sha256": sha256(saida),
        "gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "pandas": pd.__version__,
        "requests": requests.__version__,
    }
    (saida.parent / "MANIFESTO.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifesto, ensure_ascii=False, indent=2))
    if manifesto["tamanho_mb"] > 50:
        print("\nAVISO: acima de 50 MB. O GitHub avisa a partir de 50 MB e recusa acima de 100 MB. "
              "Veja a alternativa (Release + Zenodo) no README.")


if __name__ == "__main__":
    main()
