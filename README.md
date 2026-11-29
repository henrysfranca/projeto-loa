# Previsão inicial de receita tributária nas LOAs dos municípios mineiros de pequeno porte

Este projeto (Etapa 2: análise exploratória e modelagem) avalia as previsões iniciais de receita tributária das Leis Orçamentárias Anuais (LOAs) de municípios de Minas Gerais com até 20.000 habitantes. Duas perguntas guiam a análise:

- **H1 (viés):** o erro médio da previsão da LOA, medido em log-razão, é diferente de zero?
- **H2 (benchmark):** a LOA tem perda média menor do que a de uma regra simples (N1), construída só com a informação disponível na época da elaboração da LOA?

As métricas, a amostra, a janela e as regras de exclusão foram registradas em `decisoes_pre_definidas.md` antes da estimativa de H1 e H2.

## Método em resumo

| Item | Definição |
|------|-----------|
| Amostra | 663 prefeituras de MG com até 20.000 habitantes, 2015 a 2025 |
| P | Previsão inicial da receita tributária (RREO, Anexo 01) |
| R | Receita tributária realizada até o 6º bimestre |
| Erro da LOA | e_LOA = ln(R / P). Positivo indica que a LOA subestimou a receita |
| Regra N1 | N1(t) = R(t−2) × (1 + IPCA acumulado de janeiro a agosto de t−1) |
| Erro da regra | e_N1 = ln(R / N1) |
| Perda | Quadrática do log-razão (primária) e absoluta (secundária) |
| Inferência | Média com erro-padrão agrupado por município, em todos os anos e ano a ano |

Faixas de porte, regras de exclusão, tratamento de outliers e limitações estão em `decisoes_pre_definidas.md`.

## Resultados principais

O painel final tem 6.952 observações município-ano (95,3% das 7.293 combinações possíveis). Foram excluídas 37 observações com (P, R) idênticos entre municípios diferentes e sinalizados 17 outliers, que permanecem no painel.

- **H1:** o erro médio é −0,071 (erro-padrão agrupado de 0,011): em média, a LOA superestima a receita. Sem os outliers, o valor é −0,069.
- **H2, perda quadrática:** não há diferença significativa entre a LOA e a regra N1. O diferencial é de +0,014 com todos os casos (p = 0,35) e de −0,002 sem outliers (p = 0,82).
- **H2, perda absoluta:** a LOA tem erro menor (−0,023, p = 0,002).

Os resultados variam entre anos e faixas de porte. As análises por faixa e por subperíodo são exploratórias e não foram corrigidas para comparações múltiplas.

## Estrutura do repositório

| Caminho | Conteúdo |
|---------|----------|
| `src/coleta_siconfi.py` | Script de coleta inicial. Comandos: `entes` (lista de entes e amostra de municípios), `piloto`, `coleta`, `ipca` e `parse`. Rode da raiz: `python src/coleta_siconfi.py entes`. Na análise final, a coleta completa foi feita por `coletar_rreo`, em `pipeline_siconfi.py` |
| `src/pipeline_siconfi.py` | Coleta completa na API do SICONFI (com cache retomável), montagem do painel e filtros de qualidade |
| `notebooks/01_eda.ipynb` | Coleta, painel, regras de exclusão, outliers, regra N1 e testes de H1 e H2 |
| `notebooks/02_modelo.ipynb` | Análises posteriores a H1 e H2: decomposição do EQM, Mincer-Zarnowitz em logs, resultados por porte e 2023 sem Martins Soares |
| `notebooks/03_eda_figuras.ipynb` | EDA e geração das quatro figuras |
| `data/raw/` | Lista de entes (`entes_20261120.json`) e série bruta do IPCA (`ipca_433.csv`) |
| `data/processed/` | `amostra_entes.csv`, `painel_bruto.csv`, `painel_final.csv`, `tabela_final.csv`, `ipca_433.csv` e `excluidos_pr_duplicado.csv` |
| `figuras/` | Figuras geradas pelo notebook 03 |
| `decisoes_pre_definidas.md` | Decisões metodológicas registradas antes dos testes |
| `ia_log.md` | Registro do uso de IA generativa |

O bruto do SICONFI fica em cache local (`notebooks/cache_siconfi/{cod_ibge}_{ano}.csv.gz`) e não é versionado por seu tamanho. Ele é gerado pela coleta.

## Fontes de dados

- **SICONFI (Tesouro Nacional):** RREO Simplificado, Anexo 01, 6º bimestre, com tentativa de RREO normal quando o simplificado não está disponível. 663 municípios, 2015 a 2025 (7.293 pedidos). O bruto é preservado sem edição, com a data de extração.
- **Lista de entes:** `data/raw/entes_20261120.json`, extraída em 20/11/2026.
- **IPCA:** Banco Central, SGS série 433 (variação mensal). Bruto em `data/raw/ipca_433.csv`; cópia usada na análise em `data/processed/ipca_433.csv`.

## Como reproduzir

**Ambiente.** Python 3.14:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Opção A: a partir dos dados já processados (rápido).** Os arquivos de `data/processed/` estão no repositório. Execute `notebooks/02_modelo.ipynb` e `notebooks/03_eda_figuras.ipynb`. Os dois leem apenas `data/processed/` e não precisam de acesso à API.

**Opção B: do zero (lento).**

1. Gere a lista de entes e a amostra: `python src/coleta_siconfi.py entes`. O arquivo da lista leva a data da execução, e a amostra pode diferir da usada na análise, porque a API pode ter atualizado as populações. Os arquivos de 20/11/2026, usados nos resultados, estão em `data/raw/` e `data/processed/`.
2. Abra `notebooks/01_eda.ipynb`. A coleta (`coletar_rreo`) faz 7.293 pedidos à API, leva tempo e é retomável pelo cache. O notebook conserva células exploratórias do desenvolvimento; as células finais geram `painel_final.csv` e `tabela_final.csv`, e o bloco final calcula o IPCA acumulado, a regra N1 e os testes de H1 e H2.
3. Execute `02_modelo.ipynb` e `03_eda_figuras.ipynb`.

**Saídas.** Testes de H1 e H2: final do `01_eda.ipynb`. Análises posteriores: `02_modelo.ipynb`. Figuras: `figuras/`.

## Reprodutibilidade

- Versões dos pacotes fixadas em `requirements.txt`.
- Data de extração registrada nos arquivos brutos.
- Não há processo aleatório nas análises finais.
- Decisões metodológicas e alterações posteriores, com data e justificativa, em `decisoes_pre_definidas.md`.

## Limitações

Em síntese: a regra N1 deixa de fora parte da inflação do período, o que tende a favorecer a LOA; o porte usa a população de 2026 para toda a janela; a exclusão de pares (P, R) idênticos é conservadora; o painel é não balanceado, com cobertura menor em 2015 a 2017; e as associações com a recessão e a inflação não foram testadas. Detalhes em `decisoes_pre_definidas.md` (seções 5, 6 e 10) e no relatório.

## Uso de IA

O uso de IA generativa está registrado, etapa por etapa, em `ia_log.md`. As decisões metodológicas, a execução do código e a conferência dos resultados são de responsabilidade do autor.