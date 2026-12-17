# Planilha: Pendências › aba "Relatos" (fila de retornos) — {{condominio.nome_curto}}

Id: `{{privado.planilhas.pendencias_id}}` · aba "Relatos" · A:N · `relatos.csv`

Tudo o que {{gestao.cargo_com_artigo}} faz no painel (Concluído, Reaberto, relato livre, resposta a pergunta) e o que as rotinas registram entra aqui, **só por acréscimo**. A linha é a fila: é salva primeiro e processada depois.

| Col. | Nome | Conteúdo |
|---|---|---|
| A | Enviado em | "AAAA-MM-DD hh:mm" (fuso do condomínio) |
| B | Código | código do item (M4, B1, P2) ou vazio |
| C | Marcação | Concluído / Reaberto / Relato / Resposta / Recado / Atualização do painel / Proposta para o dev |
| D | Texto | texto livre, ou JSON do item reescrito ("Atualização do painel") |
| E | Origem | Painel / Rotina de e-mails / E-mail de retorno / Telegram |
| F | Aplicado em | data em que foi aplicado (vazio = ainda não) |
| G | Resultado | resumo curto do que mudou |
| H | Id | id único do relato |
| I | Estado | pendente / processando / atualizado / aplicado / erro / aguarda rotina semanal / aguarda aprovação do dev |
| J | Tentativas | número |
| K | Próxima tentativa | quando tentar de novo (limite de uso: 15, 30, 60 min) |
| L | Último erro | motivo curto |
| M | Trava | "aparelho@hora"; trava com menos de 10 min não é tocada |
| N | Ref. | chave de dedupe ("email:<id da mensagem>", id do relato) |

Regras: "Atualização do painel" é o item reescrito que o painel mostra no lugar do original (a última do código vence) e nunca é reaplicada. "Proposta para o dev" é pedido estrutural: nunca aplicado sozinho. A rotina semanal só trata linhas com F vazio. No motor Python a mesma fila é a tabela `relatos` (canal + update_id únicos).
