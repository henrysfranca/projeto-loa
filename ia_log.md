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

## Próximas entradas

```
## DD/MM/AAAA
- IA: ...
- Eu verifiquei: ...
```

## Declaração

Usei IA como apoio, de forma crítica e transparente. As decisões metodológicas, a execução do código e a conferência dos resultados são minhas.
