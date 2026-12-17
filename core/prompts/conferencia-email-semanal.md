# Conferência do e-mail semanal — {{condominio.nome}}

> Usada no PASSO 4 da tarefa semanal e em check-ins únicos ("conferir o e-mail de dd/mm"). Se houver dois check-ins para a mesma data, fazer só uma vez.

Ler a mensagem enviada com `get_message` (`FULL_CONTENT`) e conferir:

- [ ] título com a semana; assunto no formato "{{condominio.nome_curto}} – semana de dd/mm a dd/mm" (com prefixo de alerta ou de teste quando couber)
{{#se modulos.financeiro}}- [ ] alerta de financeiro no topo se, e só se, o PASSO 1 i detectou a falta, com "Cobrar a administradora" e "Site da administradora"
{{/se}}- [ ] botão em cada Ação da semana que tenha mensagem
{{#se modulos.manutencao}}- [ ] um botão de WhatsApp para cada item de manutenção com telefone
{{/se}}{{#se modulos.extraordinario}}- [ ] seção Extraordinário quando houver E# abertos, com "Abrir e-mail" e, se couber, "Responder"
{{/se}}{{#se modulos.cotacoes}}- [ ] botões de follow-up (Cco) e "para todos"
{{/se}}- [ ] links "Abrir planilha" nas seções
{{#se modulos.financeiro}}- [ ] Financeiro: links para os arquivos e o Histórico, mês de referência, comparação com a prestação anterior, cartões empilhados (fundo de reserva da prestação, sem cálculo), "Onde está o dinheiro", grupos e maiores despesas
{{/se}}{{#se modulos.melhorias}}- [ ] Melhorias com os B# abertos e o link da planilha
{{/se}}- [ ] Pontos de atenção com as linhas "Atenção" abertas
{{#se modulos.paineis}}- [ ] e-mails "[Próximos passos]" aplicados nas planilhas antes do e-mail, sem virar E#
- [ ] botões dos painéis no rodapé
{{/se}}- [ ] nenhum texto branco (`color:#fff`, `#ffffff`)
- [ ] regra do celular: nenhuma largura fixa em px (`width="NNN"` sem %, `width:NNNpx`, `min-width`, `max-width` em px), nenhum `font-size` abaixo de 13px
- [ ] versão texto presente, na mesma ordem
- [ ] nenhum link `google.com/url?q=`, `file://` ou URL crua visível

Faltou algo: corrigir e reenviar uma única vez e dizer no resumo.
