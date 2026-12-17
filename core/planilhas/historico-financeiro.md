# Planilha: Histórico financeiro — {{condominio.nome_curto}}

Id: `{{privado.planilhas.historico_financeiro_id}}` · na pasta 01 — Financeiro · aba "Histórico" · A:Q · `historico-financeiro.csv`

A Mês | B Fonte (Balancete / Prestação de contas / Balancete + Prestação) | C Arquivo (fórmula HYPERLINK; havendo os dois, a prestação em C e o balancete citado em P) | D Saldo total (recursos) | E Receitas ordinárias | F Despesas | G Fundo de reserva arrecadado | H Saldo do fundo de reserva | I Conta ordinária | J Inadimplência (unidades em débito) | K Rateio do déficit | L Pessoal | M Consumos | N Manutenções | O Administrativas e diversas | P Observações | Q Registrado em (AAAA-MM-DD)

- Uma linha por mês, em ordem cronológica. Mês novo: append. Dado que chega depois (ex.: a prestação depois do balancete): update na mesma linha.
- H, I e J vêm só da prestação de contas; ficam em branco até ela chegar.
- Divergência: mantém o número da prestação e anota em P.
- Regras de leitura: `core/regras/financeiro.md`.
