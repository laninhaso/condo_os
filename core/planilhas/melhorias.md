# Planilha: Melhorias e eventos extraordinários — {{condominio.nome_curto}}

Id: `{{privado.planilhas.melhorias_id}}`

## Aba "Melhorias" (A:Q) · `melhorias.csv`

| Col. | Nome | Automação escreve? |
|---|---|---|
| A | Código (B#) | ao criar |
| B | Melhoria | não |
| C | Escopo | não |
| D | Situação atual | **sim** |
| E | Prioridade ("n – rótulo") | não |
| F | Custo estimado | não |
| G | Base da estimativa (fato × estimativa) | não |
| H | Como implementar | não |
| I | Quem decide e quórum | não |
| J | Plano financeiro | não |
| K | Fornecedores sugeridos | não |
| L | O que falta confirmar | não |
| M | Próxima ação | **sim** |
| N | Status (Aberto, Em espera, Aprovado, Em execução, Concluído, Descartado) | **sim** |
| O | Aberto em | ao criar |
| P | Última atualização | **sim** |
| Q | Histórico | **sim** |

## Aba "Fornecedores" · `melhorias-fornecedores.csv`
A Melhoria | B Empresa | C Telefone | D Site/fonte | E Observação | **F Cotação pedida em** | **G Resposta** (automação escreve só F e G).

## Abas de consulta
Payback, rateio e outras análises: só leitura para as automações.

Regras: automações só escrevem em D, M, N, P, Q (Melhorias) e F, G (Fornecedores), com base em e-mail ou relato; não alteram custos, quóruns nem planos (F a L). Separar FATO de ESTIMATIVA.
