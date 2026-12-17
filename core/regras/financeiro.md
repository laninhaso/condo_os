# Financeiro mensal

## Fontes e precedência
- **Mês de referência** = {{financeiro.referencia}}. Ele se repete no e-mail semanal até chegar o próximo; não dizer "sem novidades".
- **Comparação** com a {{financeiro.comparar_com}}, só nas rubricas equivalentes. Onde não forem equivalentes, comparar o que dá e avisar numa linha ("Não comparado: …"). Se a prestação do mês anterior não existir, comparar com o balancete do mês anterior e dizer isso na linha de fonte.
- **Saldo do fundo de reserva** e **inadimplência** vêm só da prestação de contas mais recente, com o mês dela. Não calcular, não estimar e não perguntar à administradora sobre o fundo. Sem dado do mês: lacuna + último valor conhecido com o mês.
- Divergência entre balancete e prestação: vale a prestação; anotar em Observações.

## Arquivos
- Pasta 01 — Financeiro (`{{privado.drive.financeiro_id}}`). Nomes padrão: `AAAA-MM Balancete.<ext>` e `AAAA-MM Prestacao de contas.pdf`. O mês de competência sai do **conteúdo** do arquivo, não da data do e-mail.
- Base de tudo: planilha Histórico financeiro (`core/planilhas/historico-financeiro.md`). Uma linha por mês; mês novo com append, dado que chega depois com update; nunca duplicar mês.

## Como ler o balancete
Colunas: {{financeiro.balancete_colunas}}. Cada conta termina numa linha "Total"; a última linha "Saldo Final" traz total de entradas, de saídas e saldo.

1. **Saldo total em caixa** = saldo final (conta ordinária + fundo de reserva; equivale ao "Total dos recursos" da prestação).
2. **Receitas ordinárias** = total de entradas − entradas da conta {{financeiro.plano_contas.fundo_reserva}}.
3. **Despesas** = total de saídas − {{financeiro.plano_contas.excluir_despesa}}.
4. **Fundo de reserva arrecadado** = total da conta {{financeiro.plano_contas.fundo_reserva}}.
5. **Rateio do déficit** = total da conta {{financeiro.plano_contas.rateio_deficit}}; mostrar o valor e a parcela em curso.
6. **Despesas por grupo**, pelos prefixos do plano de contas da administradora:
   - Pessoal: {{financeiro.plano_contas.pessoal}}
   - Consumos: {{financeiro.plano_contas.consumos}}
   - Manutenções: {{financeiro.plano_contas.manutencoes}}
   - Administrativas e diversas: {{financeiro.plano_contas.administrativas}}
7. **5 maiores despesas** do mês (favorecido, descrição curta, valor), ignorando {{financeiro.ignorar_maiores}}. Não vão para a planilha: ler do arquivo.

Rubricas especiais deste condomínio: {{financeiro.rubricas_especiais}}.

## Como ler a prestação de contas
Conta ordinária (saldo inicial, receitas, despesas, saldo final), Conta Fundo de Reserva (saldo inicial, arrecadação, desembolsos, saldo final), total dos recursos, "Unidades em débito" (cobrança administrativa, ações ajuizadas, acordo, total), despesas por grupo e conciliação bancária.

## Plano B: o financeiro não chegou
- A partir do dia {{administradora.dia_cobranca}}, se o Histórico não tiver o balancete ou a prestação do mês anterior: criar (sem duplicar) uma pendência O# "Buscar … no site da administradora", pôr alerta no topo e no assunto do e-mail e oferecer o botão de cobrança à administradora.
- A busca no site é **manual**, feita pelo projeto no computador {{gestao.do_cargo}} (`core/prompts/plano-b-site-administradora.md`). Tarefa agendada nunca acessa o site e ninguém digita senha.
- Quando o arquivo chegar (por e-mail ou salvo na pasta), a tarefa semanal processa e marca a pendência como Resolvido.

## Alertas que valem a pena
Fundo de reserva cobrindo conta ordinária negativa; multa de atraso da convenção acima do limite legal (2%, CC art. 1.336 §1º); 13ª parcela da administradora; dívida perto de prescrever (5 anos). Sempre com "confirmar com advogado", sem análise jurídica extensa.

Fora do e-mail por ora: {{financeiro.automacao_futura}}.
