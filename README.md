# Previsão inicial de receita tributária nas LOAs dos municípios mineiros de pequeno porte

Este projeto (Etapas 2 e 3: análise exploratória, modelagem, resultados e robustez) avalia as previsões iniciais de receita tributária das Leis Orçamentárias Anuais (LOAs) de municípios de Minas Gerais com até 20.000 habitantes. Duas perguntas guiam a análise:

- **H1 (viés):** o erro médio da previsão da LOA, medido em log-razão, é diferente de zero?
- **H2 (benchmark):** a LOA tem perda média menor do que a de uma regra simples (N1), construída só com a informação disponível na época da elaboração da LOA?

As métricas, a amostra, a janela e as regras de exclusão foram registradas em `decisoes_pre_definidas.md` antes da estimativa de H1 e H2. Os procedimentos da Etapa 3 foram definidos depois de conhecidos os resultados da Etapa 2 e são tratados como análise de sensibilidade (exploratória).

**Autor:** Henry Silva França, Bacharelado em Ciências Econômicas, Universidade Federal de Juiz de Fora. Disciplina: Modelagem Econômica e Ciência de Dados. Professor: Paulo César Coimbra Lisbôa.

**Artigo:** [`artigo/ArtigoFinal_LOA.pdf`](artigo/ArtigoFinal_LOA.pdf)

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
| Inferência registrada (Etapa 2) | Média com erro-padrão agrupado por município, em todos os anos e ano a ano |
| Inferência adicional (Etapa 3) | Erro-padrão agrupado em duas dimensões (município e ano), teste de Ibragimov-Müller (IM) e inversão de sinais sobre as médias anuais |
| Validação fora da amostra (Etapa 3) | Janela expansiva, anos de teste de 2019 a 2025, treino apenas com anos ≤ t−2 |
| Simulação de poder (Etapa 3) | Teste de viés, 400 réplicas, semente 2026 (`src/simulador_poder.py`) |

Faixas de porte, regras de exclusão, tratamento de outliers e limitações estão em `decisoes_pre_definidas.md`.

## Resultados principais

O painel final tem 6.952 observações município-ano (95,3% das 7.293 combinações possíveis). Foram excluídas 37 observações com (P, R) idênticos entre municípios diferentes e sinalizados 17 outliers, que permanecem no painel.

### Etapa 2: especificação registrada (erro-padrão agrupado por município)

- **H1:** o erro médio é −0,071 (erro-padrão agrupado de 0,011): em média, a LOA superestima a receita. Sem os outliers, o valor é −0,069.
- **H2, perda quadrática:** não há diferença significativa entre a LOA e a regra N1. O diferencial é de +0,014 com todos os casos (p = 0,35) e de −0,002 sem outliers (p = 0,82).
- **H2, perda absoluta:** a LOA tem erro menor (−0,023, p = 0,002).

### Etapa 3: inferência por ano, robustez e validação fora da amostra

O erro-padrão por município não captura o choque comum a todos os municípios em um mesmo ano. Por isso, a Etapa 3 refaz os testes sobre as 11 médias anuais (9 em H2, pois a N1 existe a partir de 2017). As análises abaixo são exploratórias e não foram corrigidas para comparações múltiplas.

| Teste | Média das médias anuais | IC 95% (IM) | p (IM) | p (sinais) | p (2 dim.) | p (município) |
|-------|------------------------|-------------|--------|------------|------------|---------------|
| H1: e_LOA | −0,0754 | [−0,141; −0,010] | 0,028 | 0,033 | 0,040 | < 0,001 |
| H2: d (quadrática) | +0,0147 | [−0,003; +0,033] | 0,097 | 0,098 | 0,245 | 0,354 |
| H2: d_abs (absoluta) | −0,0205 | [−0,053; +0,012] | 0,178 | 0,172 | 0,148 | 0,002 |

- **H1:** o sinal e a magnitude se mantêm em todos os cenários (sem outliers, sem 2020, sem Martins Soares em 2023 e com winsorização). A significância a 5% resiste à inferência por ano na amostra completa, mas é frágil: sem 2020, o erro-padrão em duas dimensões dá p = 0,056. O viés se concentra em 2015–2020 e nos municípios menores.
- **H2:** não é confirmada. Na perda quadrática não há diferença significativa e o sinal troca quando os outliers saem. A vantagem da LOA na perda absoluta, presente com agrupamento por município, não se sustenta com inferência por ano. Retirar um ano por vez altera a conclusão em dois casos (sem 2022 na quadrática; sem 2017 na absoluta), o que indica fragilidade, e não evidência a favor de um dos modelos.
- **Poder:** com viés verdadeiro igual a zero, o teste agrupado só por município rejeita 49,8% das vezes (nível nominal de 5%); o IM rejeita 5,2% e a inversão de sinais, 5,8%. O poder do IM é de 83,5% para um viés de 0,10 e de 67,8% para 0,08. O viés estimado em H1 fica na faixa de poder inferior a 80%. A simulação cobre o teste de viés, não o de H2.
- **Fora da amostra (2019–2025, 4.462 observações):** a N1 calibrada pela mediana histórica do erro teve EQM de 0,1248, contra 0,2168 da LOA (razão de 0,58; p = 0,001 pelo IM), e superou a LOA nos sete anos. Calibrar a própria LOA não melhorou o desempenho. É um resultado exploratório, com sete anos de teste e janela de treino curta no início; não demonstra superioridade geral da N1.
- **Pendência de dados:** o P de Martins Soares em 2023 (R$ 1.000) está em conferência com o portal da transparência. Sem esse município, o diferencial médio quadrático cai de +0,0137 para +0,0036.

Os resultados variam entre anos e faixas de porte. As análises por faixa e por subperíodo são exploratórias.

## Estrutura do repositório

| Caminho | Conteúdo |
|---------|----------|
| `src/coleta_siconfi.py` | Script de coleta inicial. Comandos: `entes` (lista de entes e amostra de municípios), `piloto`, `coleta`, `ipca` e `parse`. Rode da raiz: `python src/coleta_siconfi.py entes`. Na análise final, a coleta completa foi feita por `coletar_rreo`, em `pipeline_siconfi.py` |
| `src/pipeline_siconfi.py` | Coleta completa na API do SICONFI (com cache retomável), montagem do painel e filtros de qualidade. Contém trechos de desenvolvimento; ver o aviso em "Como reproduzir" |
| `src/dados_brutos.py` | Carrega o snapshot (ou coleta da API com `forcar_api=True`) |
| `src/empacotar_bruto.py` | Junta o cache em um snapshot e gera o manifesto |
| `src/simulador_poder.py` | Testes de inferência sobre médias anuais e simulação de poder do teste de viés (ver "Simulador de poder") |
| `src/verificar_reproducao.py` | Confere os resultados das Etapas 2 e 3 com os valores do artigo (ver "Como reproduzir") |
| `notebooks/01_eda.ipynb` | Carregamento do bruto (snapshot), painel, regras de exclusão, outliers, regra N1 e testes de H1 e H2 |
| `notebooks/02_modelo.ipynb` | Análises posteriores a H1 e H2: decomposição do EQM, Mincer-Zarnowitz em logs, resultados por porte e 2023 sem Martins Soares |
| `notebooks/03_eda_figuras.ipynb` | EDA e geração das quatro figuras |
| `notebooks/04_resultados_fase3.ipynb` | Resultados da Etapa 3: inferência por ano, robustez, validação fora da amostra e simulação de poder (ver "Notebook 04") |
| `resultados_fase3/` | Tabelas gravadas pelo notebook 04 (ver "Saídas da Etapa 3") |
| `data/raw/` | Snapshot do SICONFI (`rreo_anexo01_snapshot.csv.gz`), `MANIFESTO.json`, lista de entes e IPCA bruto |
| `data/processed/` | `amostra_entes.csv`, `painel_bruto.csv`, `painel_final.csv`, `tabela_final.csv`, `ipca_433.csv` e `excluidos_pr_duplicado.csv` |
| `artigo/` | Artigo em PDF (`ArtigoFinal_LOA.pdf`) |
| `figuras/` | Figuras geradas pelos notebooks 03 e 04 |
| `decisoes_pre_definidas.md` | Decisões metodológicas registradas antes dos testes |
| `ia_log.md` | Registro do uso de IA generativa |

O cache local por município e ano (`notebooks/cache_siconfi/`) não é versionado; o que vai ao repositório é o snapshot consolidado em `data/raw/`.

## Dicionário de `data/processed/tabela_final.csv`

| Coluna | Significado |
|--------|-------------|
| `id_ente` | Código do município (IBGE) |
| `ano_ref` | Ano da LOA |
| `ente` | Nome do município |
| `populacao` | População da lista de entes (2026) |
| `porte` | Faixa: `ate_5k`, `5k_10k` ou `10k_20k` |
| `P` | Previsão inicial da receita tributária (R$) |
| `R` | Receita tributária realizada até o 6º bimestre (R$) |
| `e_LOA` | ln(R / P) |
| `flag_outlier` | Verdadeiro quando \|e_LOA\| > 2 ou P < 10.000 |
| `R_lag2` | R de dois anos antes (R$) |
| `fator_ipca` | 1 + IPCA acumulado de janeiro a agosto de t−1 |
| `N1` | Previsão da regra simples: `R_lag2` × `fator_ipca` (R$) |
| `e_N1` | ln(R / N1) |
| `d` | e_LOA² − e_N1² (negativo: a LOA errou menos) |

As colunas da regra N1 ficam vazias em 2015 e 2016 e quando não há R de dois anos antes.

## Notebook 04: resultados da Etapa 3

`notebooks/04_resultados_fase3.ipynb` lê `data/processed/tabela_final.csv`, tem as saídas salvas e grava suas tabelas em `resultados_fase3/`.

| Seção | Conteúdo |
|-------|----------|
| 3 | Inferência de H1 e H2: erro-padrão por município, erro-padrão em duas dimensões (10 graus de liberdade), teste de Ibragimov-Müller e inversão de sinais sobre as médias anuais |
| 4 | Robustez: sem outliers, sem 2020, sem Martins Soares em 2023, winsorização a 1% e 99%, retirada de um ano por vez, faixas de porte e subperíodos, Mincer-Zarnowitz com erro-padrão em duas dimensões |
| 5 | Validação fora da amostra (2019 a 2025): LOA, N1 e combinações, com e sem calibração pela mediana histórica do erro |
| 6 | Simulação de poder do teste de viés, com `src/simulador_poder.py` |

O notebook reimplementa uma análise gerada originalmente por um script de IA (`analise_fase3.py`, não versionado). A comparação automática com as tabelas daquele script não foi executada, e os principais valores coincidem com os esperados anotados no próprio notebook.

## Saídas da Etapa 3

`resultados_fase3/` guarda as tabelas das seções 3 a 6 do notebook 04. As figuras da Etapa 3 vão para `figuras/` (por exemplo, `fig3_oos.png`, com a razão de EQM fora da amostra, e `fig4_poder.png`, com a taxa de rejeição por viés verdadeiro). As figuras `fig1` a `fig4` do notebook 03 têm nomes próprios (`fig1_cobertura.png`, `fig2_distribuicoes.png`, `fig3_erro_ano.png` e `fig4_erro_porte.png`).

| Arquivo | Conteúdo |
|---------|----------|
| `t_inferencia.csv` | H1 e H2 por cenário e procedimento de inferência |
| `t_anual.csv` | Médias anuais de e_LOA, d e d_abs |
| `t_leave_one_year_out.csv` | H2 com a retirada de um ano por vez |
| `t_porte.csv` | Inferência por faixa de porte |
| `t_periodo.csv` | H1 nos subperíodos 2015–2020 e 2021–2025 |
| `t_mz.csv` | Regressão de Mincer-Zarnowitz em logs |
| `t_oos.csv` | Validação fora da amostra, com todos os casos e sem outliers |
| `t_oos_por_ano.csv` | Erro quadrático médio fora da amostra por ano |
| `t_oos_por_ano_abs.csv` | Erro absoluto médio fora da amostra por ano |
| `t_poder.csv` | Simulação de poder do teste de viés |

| Figura | Gerada por |
|--------|------------|
| `fig1_cobertura.png`, `fig2_distribuicoes.png`, `fig3_erro_ano.png`, `fig4_erro_porte.png` | Notebook 03 |
| `fig1_erro_anual.png`, `fig2_robustez.png`, `fig3_oos.png`, `fig4_poder.png` | Notebook 04 |

## Simulador de poder

`src/simulador_poder.py` reúne as funções de inferência sobre médias anuais e a simulação usada na seção 6 do notebook 04. Depende de `numpy`, `pandas` e `scipy`.

| Função | Para que serve |
|--------|----------------|
| `test_im` | Teste de Ibragimov-Müller: teste t sobre as médias anuais, com T−1 graus de liberdade |
| `make_signs` e `test_wild` | Inversão de sinais das médias anuais, com enumeração exata dos 2^T sinais |
| `test_pooled` e `test_cluster_mun` | Testes sobre as observações individuais, sem agrupamento e agrupado por município (usados como contraste) |
| `calibrate_from_panel` | Calibra os desvios de município, de ano e idiossincrático a partir do painel |
| `Design` e `run_scenario` | Definem o desenho simulado e estimam a taxa de rejeição de cada método para cada viés verdadeiro |
| `min_detectable` | Menor viés detectável com o poder escolhido |

A simulação foi calibrada no erro da LOA sem outliers, com 400 réplicas e semente 2026. Ela mede o tamanho e o poder do teste de **viés** (H1) e não cobre os testes de H2.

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

No Linux ou macOS, ative o ambiente com `source .venv/bin/activate`.

**Opção A: a partir dos dados já processados (rápido).** Os arquivos de `data/processed/` estão no repositório. Execute `notebooks/02_modelo.ipynb`, `notebooks/03_eda_figuras.ipynb` e `notebooks/04_resultados_fase3.ipynb` (Restart & Run All). Os três leem apenas `data/processed/` e não precisam de acesso à API. O notebook 04 usa `src/simulador_poder.py`, que precisa estar em `src/`.

**Opção B: do bruto congelado (recomendada para conferir tudo).** Parte do snapshot da API do SICONFI versionado em `data/raw/rreo_anexo01_snapshot.csv.gz`, extraído na data registrada em `data/raw/MANIFESTO.json`, que traz também o hash SHA-256 do arquivo. Não precisa de internet.

1. Execute `notebooks/01_eda.ipynb` do início ao fim (Restart & Run All). Ele monta o painel, aplica as regras de exclusão, gera `painel_final.csv` e `tabela_final.csv`, e calcula o IPCA acumulado, a regra N1 e os testes de H1 e H2.
2. Execute `02_modelo.ipynb`, `03_eda_figuras.ipynb` e `04_resultados_fase3.ipynb`. O notebook 04 regrava as tabelas em `resultados_fase3/`.
3. Confira com `python src/verificar_reproducao.py`, que deve terminar em "REPRODUÇÃO CONFIRMADA". Ele recalcula H1 e H2 (Etapa 2) a partir de `tabela_final.csv` e compara as tabelas de `resultados_fase3/` (Etapa 3) com os valores do artigo. Para a Etapa 3, execute antes o notebook 04, que regrava essas tabelas.

**Opção C: coleta ao vivo na API (lenta; pode divergir).** A API é pública e não exige chave. Em `01_eda.ipynb`, use `carregar_bruto(entes, anos=range(2015, 2026), forcar_api=True)`: são 7.293 pedidos, retomáveis pelo cache local em `notebooks/cache_siconfi/` (não versionado). Os municípios podem retificar dados, então os números podem diferir dos do relatório. Para gerar um novo snapshot: `python src/empacotar_bruto.py --data-extracao AAAA-MM-DD`.

**Aviso sobre `src/pipeline_siconfi.py`.** O módulo contém funções usadas na análise (como `coletar_rreo`), mas também trechos da fase de desenvolvimento que não correspondem às decisões finais, como o filtro de linhas por nome de conta, o cálculo do IPCA e os testes de `testar`. As definições finais estão nos notebooks e em `decisoes_pre_definidas.md`; em caso de divergência, os notebooks prevalecem.

**Saídas.** Testes de H1 e H2 da especificação registrada: final do `01_eda.ipynb`. Análises posteriores: `02_modelo.ipynb`. Figuras da EDA: `figuras/`, pelo `03_eda_figuras.ipynb`. Inferência por ano, robustez, validação fora da amostra e poder: `04_resultados_fase3.ipynb` e `resultados_fase3/`.

## Reprodutibilidade

- Versões dos pacotes fixadas em `requirements.txt`.
- Data de extração e hash do snapshot em `data/raw/MANIFESTO.json`. Testado com Python 3.14.7 (Windows). Os quatro notebooks também foram reexecutados em Linux com Python 3.13, com os mesmos resultados.
- A única etapa com processo aleatório é a simulação de poder (seção 6 do notebook 04), com semente fixa (2026).
- Decisões metodológicas e alterações posteriores, com data e justificativa, em `decisoes_pre_definidas.md`.

## Limitações

Em síntese: a regra N1 deixa de fora parte da inflação do período, o que tende a favorecer a LOA; o porte usa a população de 2026 para toda a janela; a exclusão de pares (P, R) idênticos é conservadora; o painel é não balanceado, com cobertura menor em 2015 a 2017; as associações com a recessão e a inflação não foram testadas; com 11 anos, os testes por médias anuais têm baixo poder; e as análises por ano, porte, subperíodo e fora da amostra são exploratórias e não foram corrigidas para comparações múltiplas. Detalhes em `decisoes_pre_definidas.md` (seções 5, 6 e 10) e no artigo.

## Uso de IA

O uso de IA generativa está registrado, etapa por etapa, em `ia_log.md`. As decisões metodológicas, a execução do código e a conferência dos resultados são de responsabilidade do autor.