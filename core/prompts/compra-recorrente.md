# Tarefa agendada: pedido mensal de material de limpeza — {{condominio.nome}}

> Agenda: `{{compras.limpeza.cron}}` ({{compras.limpeza.hora}}, dias {{compras.limpeza.dia_inicio}} a {{compras.limpeza.dia_fim}}; só age no dia certo) · sessão persistente.
> Origem: prompt real da tarefa mensal (transcrição de 11/12/2026), generalizado. Separada do e-mail semanal: não alterar aquela.

Rodada mensal do pedido de orçamento de material de limpeza.

0) **Data.** O pedido sai no dia {{compras.limpeza.dia_inicio}} ou, se não for dia útil, no próximo dia útil. Dia útil = segunda a sexta que não seja feriado ({{calendario.feriados}}; na dúvida, conferir em fonte oficial na web). Se hoje NÃO for o primeiro dia útil a partir do dia {{compras.limpeza.dia_inicio}}, ou se o e-mail deste mês já foi enviado (procurar no Gmail o assunto "Material de limpeza – pedido de orçamento (MM/AAAA)"), encerrar sem fazer nada e sem postar.

1) Ler a planilha Material de limpeza (`{{privado.planilhas.limpeza_id}}`): aba "Lista" (coluna A) e aba "Fornecedor" (A nome, B telefone/WhatsApp, C preferência, D pagamento, E e-mail, F observação). Usar como estiver no dia; não inventar itens nem fornecedores.

2) Mensagem aprovada:
"Bom dia! Aqui é {{gestao.cargo_com_artigo}} do {{condominio.nome}}, em {{condominio.cidade}}. Gostaria de um orçamento para o pedido de material de limpeza do próximo mês:" + lista com "- " por item (quantidade e item, texto limpo) + "Por favor, me informe também: 1. Valor de cada item e o total 2. Prazo de entrega no condomínio 3. Se aceitam pagamento por {{compras.limpeza.pagamento_preferido}} e com quantos dias 4. Se há taxa de entrega" + "Se algum item estiver em falta ou tiver outra marca, pode sugerir o similar. {{gestao.agradecimento}} {{gestao.assinatura_cargo}}".

3) Um link `https://wa.me/55<DDD+número>?text=<mensagem codificada>` por fornecedor (DDD {{whatsapp.ddd_padrao}} quando faltar).{{#se compras.limpeza.observacao_fornecedores}} {{compras.limpeza.observacao_fornecedores}}{{/se}}

4) Fornecedor com e-mail na coluna E: enviar a mesma mensagem como pedido de cotação pelo Gmail do condomínio ({{privado.conta.email_condominio}}), direto para esse e-mail, assunto "Pedido de orçamento – material de limpeza – {{condominio.nome}} (MM/AAAA)" (autorizado em {{cotacoes.envio_autorizado_em}} para e-mails de site oficial). Nunca revelar preços de outros fornecedores.

5) Enviar um e-mail só para {{privado.conta.email_condominio}}, assunto "Material de limpeza – pedido de orçamento (MM/AAAA)", em HTML, com cada fornecedor em negrito (indicando o preferencial), o link "Enviar pelo WhatsApp", quem já recebeu por e-mail e a mensagem completa em itálico.

6) Postar na conversa um resumo curto com os links. Fora o item 4, NÃO enviar nada aos fornecedores: {{gestao.cargo_com_artigo}} envia tocando nos links. Não alterar a planilha.

7) Nos dias seguintes, se as respostas chegarem (relato ou e-mail), montar o comparativo: total, prazo, {{compras.limpeza.pagamento_preferido}}, taxa de entrega, itens faltantes.
