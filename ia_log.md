# Registro de uso de IA generativa

Ferramenta: Claude (Anthropic), chat. O histórico anterior a 20/11/2026 não foi preservado. O registro começa nesta data.

## 20/11/2026

| Etapa | O que a IA fez | O que eu verifiquei |
|-------|----------------|---------------------|
| Planejamento | Sugeriu escopo e cronograma da Etapa 2 | Comparei com os critérios do plano de curso |
| Ambiente e Git | Passo a passo de VS Code, venv, commit e push | Executei os comandos e conferi o repositório no GitHub |
| Coleta | Escreveu o script do SICONFI e do IPCA | Rodei piloto e coleta completa; 853 municípios em MG e 663 na amostra, como na Fase 1 |
| Qualidade dos dados | Propôs filtros e testes (consórcios, conta intra, 2º bimestre, pares idênticos, outliers) | Rodei cada teste no notebook e conferi as contagens: 37 excluídos, 17 outliers sinalizados, painel com 6.952 pares município-ano |
| Conciliação | Leu os PDFs dos portais | Conferi Comendador Gomes 2022 (P errado no SICONFI) e Martins Soares 2023 (P errado no SICONFI) |
| Decisões pré-definidas | Redigiu o documento | Revisei, defini a data de corte do N1 e commitei antes de qualquer resultado |

**Erro da IA corrigido:** um filtro por nome de conta descartava 2015-2017. Usei o filtro por `cod_conta`, e o painel passou a cobrir 2015-2025.

**Não confirmado:** a causa dos erros de fonte e a concentração regional dos pares idênticos continuam como hipótese.

**Pendente:** reconferir a soma do portal de Martins Soares 2023 (feita pela IA); identificar o PDF sem cabeçalho.

## Declaração

Usei IA como apoio, de forma crítica e transparente. As decisões metodológicas, a execução do código e a conferência dos resultados são minhas.

## 28/11/2026
- IA: sugeriu o formato das células do notebook (03_eda_figuras) e modelos de texto para cada linha dos arquivos markdown (decisoes_pre_definidas.md e ia_log.md), incluindo a nova linha da seção 12 e a entrada deste log. Também redigiu os markdowns, apontou a repetição da seção 12 e o defeito na tabela, e propôs os comandos de commit.
- Eu verifiquei: analisei, testei e corrigi as células e os textos sugeridos antes de adotá-los, e conferi o conteúdo dos markdowns contra os dados e o código do projeto. As decisões metodológicas e a execução do código são minhas.

## 28/11/2026
- IA: revisou o notebook 03_eda_figuras; apontou que a leitura da Figura 3 era o texto do porte e propôs novo texto; corrigiu o texto sobre Comendador Gomes, que contradizia a conciliação feita; sugeriu checagens numéricas para a Seção 3 (assimetria, mediana de log10) e a limpeza de células repetidas; escreveu os comandos de commit.
- Eu verifiquei: conferi os números do notebook contra a Tabela 5 e o código (cobertura, participações por faixa, médias, desvios e quartis por porte, contagem dos 14 outliers negativos, dos 3 positivos e das 37 exclusões); rodei a célula dos intervalos de 95% da Figura 3 e confirmei quais anos incluem zero; rodei as células de assimetria e mediana de log10 da Seção 3 e ajustei o texto ao resultado; apaguei as células repetidas; executei Restart & Run All sem erro, com as quatro figuras geradas; e rodei `git status`, que mostrou working tree clean após o push.

## Etapa 3 (data não registrada)
- IA: um script gerado por IA (`analise_fase3.py`, não versionado; ferramenta não identificada) produziu as tabelas de referência, depois reimplementadas no notebook 04.
- Verificação: os valores principais coincidem com os esperados anotados no notebook. A comparação automática com os arquivos originais não foi executada.

## Draft anterior do artigo (data não registrada)
- IA (Claude): leu os arquivos do projeto, recalculou os testes a partir das médias anuais e organizou o texto.
- Eu verifiquei: conferi resultados, formulações e referências e ajustei quando necessário.

## 09/12/2026
- IA (Claude): conferiu valores com as saídas dos notebooks 01 a 04, recalculou os testes IM e de inversão de sinais, reescreveu trechos, atualizou tabelas e figuras e conferiu duas referências (Cameron; Gelbach; Miller, 2011; Ibragimov; Müller, 2010).
- Eu verifiquei: conferi e ajustei valores, resultados, formulações e referências; depois reexecutei os notebooks, e os resultados coincidiram com os reportados.

## 16/12/2026 (revisão de rigor)
- IA (Claude): ajudou a separar análises registradas, exploratórias e não testadas, reescreveu trechos, reorganizou seções e indicou referências a retirar, sem novas análises, números ou referências.
- Eu verifiquei: conferi e incorporei os trechos.

## 16/12/2026 (revisão final do documento)
- IA (Claude): conferiu a formatação, corrigiu pendências textuais e ajustou o documento ao limite de páginas.

## 16/12/2026 (introdução e repositório)
- IA (Claude): comparou o repositório com o artigo; reexecutou os notebooks em uma cópia; preparou correções no README, no requirements.txt, nas decisões, neste registro e no verificador; e apontou ajustes no artigo.

