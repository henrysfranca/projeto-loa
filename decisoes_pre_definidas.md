# Decisões pré-definidas do projeto

**Projeto:** Previsão inicial de receita tributária nas LOAs dos municípios mineiros de pequeno porte, comparada a uma regra simples ex-ante
**Etapa:** 2 (Análise exploratória e modelagem)
**Data de registro:** 20/11/2026
**Status:** registro feito **antes** de qualquer estimativa de H1 e H2. Os resultados dos testes não foram calculados nesta data.

> Regra de ouro: nenhuma métrica, janela, amostra ou regra abaixo será alterada depois de ver os resultados de H1 e H2. Qualquer mudança futura será registrada em "Alterações posteriores", com data e justificativa.

---

## 1. Pergunta e hipóteses

**Pergunta:** a previsão inicial de receita tributária feita nas LOAs dos municípios mineiros pequenos é viesada, e ela supera uma regra simples feita só com a informação disponível na época de sua elaboração?

- **H1 (viés):** o erro médio de previsão da LOA, medido em log-razão, é diferente de zero.
- **H2 (benchmark):** a LOA tem perda média menor que a da regra simples N1.

**Escopo da Etapa 2:** EDA, a regra simples N1 como modelo estatístico de referência, H1 e H2, diagnóstico de limitações. Ficam para a Etapa 3 e posteriores: regra N2 (com expectativa de mercado), modelos de aprendizado de máquina, testes de robustez adicionais, painel interativo, análise por ano eleitoral, IPTU e ISS.

## 2. Fonte e coleta

- **Fonte:** API do SICONFI (Tesouro Nacional), RREO Simplificado, Anexo 01, 6º bimestre (com tentativa de RREO normal quando o simplificado não está disponível).
- **IPCA:** Banco Central, SGS série 433 (variação mensal).
- **Coleta:** 663 municípios × 11 anos (2015 a 2025), 7.293 pedidos, com cache retomável. O bruto é preservado sem edição, com data de extração.
- **Lista de entes:** 853 municípios de MG, dos quais 663 com até 20.000 habitantes. Ano de referência da população: 2026 (campo `exercicio` da lista de entes do SICONFI, uniforme para os 663 municípios). O porte é calculado uma única vez com essa população e aplicado a toda a janela 2015-2025.

## 3. Amostra e janela

- **Amostra:** prefeituras de MG (esfera `M`) com até 20.000 habitantes.
- **Faixas de porte (fixas):** até 5.000, de 5.001 a 10.000, de 10.001 a 20.000 habitantes. A faixa de cada município é fixa ao longo de toda a janela.
- **Janela:** 2015 a 2025.
  - H1 usa todos os anos disponíveis (11 anos).
  - H2 exige R(t−2), logo só existe a partir de 2017 (9 anos; 8 sem 2020).
- **Cobertura:** as contagens por ano do painel final constam no relatório. Em 2015-2017 a cobertura é menor que de 2018 em diante.

## 4. Variáveis e métrica

- **P:** previsão inicial da receita tributária (coluna `PREVISÃO INICIAL`), ou seja, a previsão ex-ante. A previsão atualizada **não** é usada, porque incorpora informação do próprio ano.
- **R:** receita tributária realizada até o 6º bimestre (coluna `Até o Bimestre (c)`). Linhas com apenas o 2º bimestre não servem para R e ficam de fora.
- **Receita tributária:** linha com `cod_conta == "ReceitaTributaria"`. Ficam fora `ReceitaTributariaIntra` (intra-orçamentária, mesmo nome de conta), `Impostos` (subitem) e demais contas. A identificação é pelo **código**, e não pelo nome, porque o nome muda entre anos ("RECEITA TRIBUTÁRIA" em 2015-2017 e "IMPOSTOS, TAXAS E CONTRIBUIÇÕES DE MELHORIA" depois).
- **Erro da LOA:** e_LOA = ln(R / P). **Sinal:** positivo significa que a LOA subestimou a receita.
- **Erro da regra:** e_N = ln(R / N1).
- **Métrica primária:** perda quadrática do log-razão. **Secundária:** erro absoluto do log-razão.
- **Não será usado RMSE em reais**, por ser dominado pelos municípios maiores.

## 5. Regra simples de referência (N1)

N1(t) = R(t−2) × (1 + IPCA acumulado de janeiro até a data de corte do ano t−1)

- **Justificativa:** a LOA do ano t é elaborada em t−1. A regra só pode usar a informação disponível naquele momento: a receita realizada completa de t−2 e a inflação observada até a data de corte.
- **Data de corte única:** 30 de setembro de t−1. Como o IPCA de setembro só é divulgado em outubro, o acumulado usa o IPCA mensal de janeiro a agosto de t−1 (8 meses). É uma simplificação documentada, aplicada igualmente a todos os municípios e anos.
- **Correção obrigatória do código atual:** a função `montar_painel` hoje acumula a inflação de t−1 **e de t** (`range(t-lag+1, t+1)`). Isso dá à regra informação que a LOA não tinha e contradiz o princípio ex-ante. O fator é reescrito com o IPCA mensal até a data de corte, e `montar_painel(..., ipca=...)` não é usado.
- **Limitação assumida:** N1 deixa de fora a inflação entre a data de R(t−2) e dezembro de t−2, e a de setembro a dezembro de t−1. Ela tende a subestimar a receita em anos de inflação positiva, o que favorece a LOA. Por isso H2 será interpretada com cautela, e a regra N2 (inflação realizada até o corte mais expectativa Focus) fica como extensão da Etapa 3.

## 6. Regras de exclusão e qualidade dos dados

Aplicadas na ordem abaixo. A contagem de linhas ou municípios afetados em cada passo será registrada no relatório.

1. **Esfera:** só `esfera == "M"`. Foram identificadas 13.129 linhas de consórcios intermunicipais (esfera `C`), registradas sob o código IBGE do município, em um bruto de 2.210.900 linhas (sem duplicatas exatas).
2. **Conta:** só `cod_conta == "ReceitaTributaria"`.
3. **Período de R:** só 6º bimestre. A previsão inicial pode vir de qualquer bimestre, por não mudar ao longo do ano. Foram descartadas 336 linhas de 2º bimestre.
4. **Valores não positivos:** P ≤ 0 ou R ≤ 0 são excluídos (o log exige valores positivos). Sem imputação.
5. **Pares (P, R) idênticos entre municípios diferentes no mesmo ano:** excluídos como dado inválido.
   - Evidência: 14 municípios em 2018 têm P = 621.010,00 e R = 37.716,20 (R equivale a 6% de P em um ano completo). Foi verificado no bruto que as instituições são distintas e que o valor idêntico está **na própria fonte**, não na coleta nem no parse.
   - Padrão regional observado (hipótese não confirmada): a maior parte são municípios do Jequitinhonha e do Mucuri.
   - Também houve grupos menores (2 a 8 municípios) em outros anos. A regra é conservadora e pode excluir coincidências legítimas. Isso será dito no relatório.
   - Resultado: 37 linhas excluídas, guardadas em `data/processed/excluidos_pr_duplicado.csv`.
6. **Faltantes:** municípios sem dado em um ano são excluídos daquele ano, sem imputação. Compara-se incluídos e excluídos (porte e região).

Painel final: 6.952 pares município-ano.

## 7. Outliers

- **Sinalização:** |e_LOA| > 2 (R mais de 7,4 vezes P, ou menos de 14% dele) ou P < 10.000. Foram sinalizados 17 casos.
- **Tratamento:** os casos **não são removidos do banco**. H1 e H2 são reportadas **com e sem** os casos sinalizados.
- **Conferência manual:** realizada em Comendador Gomes 2022 e Martins Soares 2023, nos quais o P declarado no SICONFI diverge do portal da transparência (erro de fonte). Barra Longa 2016 não foi conciliado por falta de dado público. O painel não é corrigido caso a caso, para não enviesar a amostra.

## 8. Inferência

- **Unidade:** município-ano.
- **H1:** média de e_LOA, com erro-padrão agrupado por município.
- **H2:** diferencial de perdas d = e_LOA² − e_N² (positivo indica que a regra venceu), média com erro-padrão agrupado por município.
- **Resultados ano a ano**, porque choques de inflação são comuns a todos os municípios no mesmo ano.
- **Recortes:** por faixa de porte e com e sem 2020.
- **Não será adaptado o teste de Diebold-Mariano a painel nesta etapa**, e a escolha será justificada no relatório. Referência: Diebold e Mariano (1995).
- **Complemento:** decomposição do erro em viés² e variância, e regressão de Mincer-Zarnowitz, se couber na Etapa 2.

## 9. Reprodutibilidade

- Repositório no GitHub com README que explica como rodar do zero.
- Semente fixa e data de extração em cada arquivo bruto.
- `requirements.txt` com as versões.
- Uso de IA registrado em `ia_log.md` (etapa, ferramenta, o que foi verificado).

## 10. Transparência sobre o momento destas decisões

As decisões das seções 4 a 6 sobre conta, esfera e período foram tomadas durante a coleta, para consertar problemas técnicos. A regra de exclusão de pares idênticos (6.5) e a regra de outliers (7) foram definidas **depois de ver a distribuição descritiva de e_LOA** (mínimo, máximo e os extremos), mas **antes de qualquer estimativa de H1 ou H2** e antes de calcular N1 e e_N. Isso será dito no relatório.

A classificação dos outliers em tipos A, B e C usa cortes exploratórios (0,30), definidos depois de ver os dados. Ela é só descritiva e não decide exclusão.

O porte usa a população da lista de entes de 2026 para toda a janela 2015-2025. Municípios que mudaram de faixa ao longo do período podem ficar classificados pelo porte atual.

## 11. Pendências abertas

- [x] Painel final montado: 6.952 pares município-ano (37 excluídos por P e R idênticos, 17 outliers sinalizados).
- [x] Conciliação manual: Comendador Gomes 2022 e Martins Soares 2023 conferidos. Barra Longa 2016 sem dado público.
- [x] Coleta da série mensal do IPCA e reescrita do fator de N1 (seção 5).
- [x] Conferência dos extremos positivos restantes de e_LOA.

## 12. Alterações posteriores
| Data | Alteração | Justificativa |
|------|-----------|---------------|
| 25/11/2026 | N1 passa a acumular o IPCA mensal de janeiro a agosto de t−1 (8 meses), e não mais até setembro. | O IPCA de setembro só é divulgado em outubro, depois da data de corte de 30/set. Alteração feita antes de qualquer estimativa de H1 ou H2. |
| 25/11/2026 | Registro de transparência: as médias anuais descritivas de e_LOA e e_N1 foram vistas antes da estimativa de H1 e H2. O N1 foi mantido como definido, sem alteração depois dessa visualização. | Evitar que a escolha do benchmark dependa dos resultados. |

| 28/11/2026 | Análises exploratórias executadas depois de H1 e H2: decomposição do EQM, Mincer-Zarnowitz em logs (adaptação), resultados por faixa de porte, divisão em 2015–2020 e 2021–2025, e conferência de 2023 sem Martins Soares. | Não faziam parte das hipóteses registradas. São reportadas como descritivas, sem correção para comparações múltiplas. |
| 28/11/2026 | EDA (notebook 03): reporta-se a cobertura (6.952 de 7.293 combinações, 95,3%), distribuições, erro por ano e por porte. Os 17 outliers e as 37 exclusões por (P, R) idênticos foram descritos sem correção nem imputação. Comendador Gomes 2022 conciliado com o portal (P equivale ao total de receitas); Martins Soares 2023 com reconferência pendente. | Descrição dos dados. Não altera nenhuma regra, métrica ou amostra registrada. |
| 16/12/2026 | Registro posterior dos procedimentos da Etapa 3: erro-padrão em duas dimensões, teste de Ibragimov-Müller, inversão de sinais, simulação de poder, cenários adicionais de robustez e validação fora da amostra. | Definidos depois de conhecidos os resultados da Etapa 2. São exploratórios e não substituem a especificação registrada. |
| 16/12/2026 | Martins Soares 2023: fica revista a descrição da seção 7 ("erro de fonte"). O RREO do 6º bimestre confirma R$ 1.000,00 como previsão inicial; a composição e a origem do valor na LOA seguem sob auditoria documental. | Alinhar o registro ao artigo. O texto original foi mantido e o dado não foi corrigido. |
