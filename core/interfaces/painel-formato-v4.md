# Painel: JSON da semana, formato versão 4

O painel monta sozinho, direto das planilhas, tudo o que é dado: título, situação, próxima ação, contato e selo de cada pendência (Pendências A:J), cada melhoria (Melhorias A:Q), a manutenção vencida ou vencendo (Manutenção › Controle), o financeiro (Histórico financeiro) e o alerta financeiro (linha aberta com processo "Financeiro"). O JSON da semana só traz o que exige **julgamento**. Tudo é opcional: sem JSON, o painel mostra todos os itens abertos.

Validação e montagem por regras: `src/condoos/painel.py` (`condoos painel-semana <id>` e `--validar`). Exemplo sintético completo: `tests/fixtures/semana_v4_sintetica.json`.

## Chaves de primeiro nível
| Chave | Tipo | O que é |
|---|---|---|
| versao | 4 | obrigatório se houver JSON |
| semana | texto | "dd/mm a dd/mm" |
| atualizado | data | AAAA-MM-DD |
| conta_email | e-mail | conta que abre os botões de e-mail (a do condomínio) |
| acoes | lista (até 3) | cada uma: cod, texto, msgs |
| mostrar | objeto | por seção, a lista de códigos em ordem (curadoria); manutenção sem código é chamada pelo Grupo da aba Controle |
| fila | lista | códigos que entram quando outro item é concluído |
| itens | objeto | por código: titulo, status (selos), resumo, proximo, contato, linhas, secao, controle, pergunta, link (rotulo, href), msgs |
| msgs | objeto | por chave: canal (whatsapp / email / link), rotulo, para, cc, bcc, assunto, texto (linhas com \n) ou href |
| financeiro | objeto | links, faixa, fundo (valor, nota), dividas (pares descrição, valor), nota |
| perguntas | lista (até 3) | id (P1…), texto |

- Seções: extra, manutencao, contratos, limpeza, orcamentos, melhorias, outros, atencao. A seção sai do Processo da linha; B# vai para melhorias; M# ou C# com "orçamentos pedidos", "propostas pedidas" ou "em cotação" na Situação vai para orcamentos. `itens[cod].secao` força outra.
- Selos: vencido, vence, cotacao, aguardando, semregistro, concluido, emdia, seguranca, economia, cobranca, agendado, novo.
- Pontos de atenção: no máximo 3. Ações da semana: no máximo 3. Perguntas gerais: no máximo 3 (só o que trava o próximo passo e não está nas planilhas, no Gmail ou no Drive).
- Mensagens em texto puro, com destinatário: o painel mostra o rascunho inteiro acima do botão e o clique só abre o WhatsApp ou o e-mail preenchido. Em `msgs` de um item ou ação vale uma chave de `msgs`, um objeto completo ou `ref` + `rotulo`.
- Manutenção sem `msgs` ganha WhatsApp automático (telefone da aba Controle). Com contrato de valor fixo, a mensagem pede só a data.

## Gravação
- O JSON vai para uma planilha semanal "Painel – semana de dd-mm a dd-mm", coluna A, em pedaços de 40.000 caracteres (o painel concatena A1:A30). Criar a planilha importando um CSV (`painel.para_csv`) evita digitar o JSON duas vezes. Pendências › aba Painel, B1:D1 = id da planilha nova, rótulo da semana, data. A planilha da semana anterior pode ir para a lixeira só depois da troca.

## Curadoria (menos fadiga)
Para cada item: "precisa fazer, decidir ou saber disto AGORA?". Se não, fora (no máximo "Sem novidade: M3, C4"). Alerta não rouba a cena: nada de alerta no assunto da vitrine nem como primeira seção. Riscos conhecidos das melhorias só entram na semana em que pedem ação concreta, no máximo uma vez por mês.
