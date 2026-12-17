# Aprovação humana e envio

| Ação | Regra |
|---|---|
| Pedido de cotação a fornecedor **novo**, para e-mail do site oficial, sem revelar o valor atual | sai pelo e-mail do condomínio sem nova aprovação (autorizado em {{cotacoes.envio_autorizado_em}}); no máximo {{cotacoes.max_novos_por_semana}} por semana |
| Mensagem a fornecedor **atual** (agendamento, renegociação, rescisão, notificação) | sempre esboço ou botão; nada sai sem aprovação explícita |
| Comunicado a moradores | sempre esboço: versão curta para WhatsApp + versão completa para e-mail; assinatura {{gestao.do_cargo}} |
| Cobrança, ação judicial, execução, usucapião | só esboço, endereçado à administradora |
| Advogado | {{advogado.canal}} |
| Resposta a pedido extraordinário (E#) | só rascunho em botão "Responder" |
| WhatsApp | sem API: links `https://wa.me/55DDDNUMERO?text=...` que {{gestao.cargo_com_artigo}} toca para enviar (DDD {{whatsapp.ddd_padrao}} quando faltar; telefone fixo pode não ter WhatsApp) |
| Gravação em planilha | automática, dentro das regras de `planilhas.md` |
| Drive | automações só **criam** arquivos nas pastas designadas; não apagam, não movem o que não criaram, não compartilham |
| Memória (`{{memoria.arquivo}}`) | tarefas agendadas só leem; quem grava é a conversa dona, uma por vez |
| Prompt de tarefa agendada | só muda com aprovação explícita {{gestao.do_cargo}} (cartão de aprovação) |

Contato único válido da administradora: {{privado.administradora.contato_nome}} ({{privado.administradora.contato_email}}). Não usar outro endereço.
