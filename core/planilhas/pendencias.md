# Planilha: Pendências da semana — {{condominio.nome_curto}}

Id: `{{privado.planilhas.pendencias_id}}` · aba "Pendências" · A:K · cabeçalho em `pendencias.csv`

| Col. | Nome | Quem escreve |
|---|---|---|
| A | Código (M#, C#, L#, O#, E#) | automações e conversas |
| B | Processo (Manutenção, Contratos, Limpeza, Financeiro, Extraordinário, Atenção, Outros) | automações e conversas |
| C | Assunto | automações e conversas |
| D | Situação atual | automações e conversas |
| E | Próxima ação | automações e conversas |
| F | Contato | automações e conversas |
| G | Status (Aberto / Em espera / Resolvido) | automações, conversas, Kanban |
| H | Aberto em | quem cria a linha |
| I | Última atualização (AAAA-MM-DD) | quem altera a linha |
| J | Histórico (`; dd/mm/aaaa: o que mudou (fonte: …)`) | quem altera a linha |
| K | Origem (chaves separadas por ";": `email:<id>`, `controle:<grupo>|<prestador>`, `titulo:<título normalizado>`) | rotinas e painel (dedupe e códigos persistentes) |

Regras: códigos em `core/regras/codigos-e-status.md`. Nunca apagar linhas. As conversas lançam aqui o que {{gestao.cargo_com_artigo}} relata ao longo da semana. Uma aba antiga de financeiro, se existir, está obsoleta: o financeiro vive no Histórico financeiro.

Outras abas desta planilha: **Relatos** (fila de retornos, `relatos.md`), **Cadastro do condomínio** (`cadastro-condominio.md`) e **Painel** (B1 = id da planilha semanal "Painel – semana de …", C1 = rótulo da semana, D1 = data).
