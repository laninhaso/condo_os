# Planilha: Manutenção — {{condominio.nome_curto}}

Id: `{{privado.planilhas.manutencao_id}}`

## Aba "Controle" (A:K) · `manutencao-controle.csv`

| Col. | Nome | Observação |
|---|---|---|
| A | Grupo | |
| B | Item / equipamento | |
| C | Próxima data | **fórmula** `=EDATE(E;F)`; não escrever |
| D | Situação | **fórmula** (Vencido / Vence em breve / Em dia); não escrever |
| E | Última execução | atualizada por relato ou e-mail do prestador |
| F | Periodicidade (meses) | número, "Contínuo" ou "Sob demanda" (sem alerta) |
| G | Prestador | |
| H | Telefone | |
| I | E-mail do prestador | |
| J | Avisar com (dias) | |
| K | Observações | |

Linha nova copia as fórmulas de C e D da linha anterior.

## Aba "Histórico" (A:J, linha mais recente no topo) · `manutencao-historico.csv`

Data | Grupo | Item | Serviço | Prestador | Valor | Situação | Garantia/NF | Obs | **J = Garantia da peça trocada (válida até)**

- Coluna J com formatação condicional: amarela nos 30 dias antes de vencer; cinza riscada depois de vencida. Só lançar com NF, proposta ou relato.
- Serviço feito com data comprovada: nova linha no topo + atualizar Controle!E. Valor ausente fica em branco e aparece como lacuna no e-mail.

## Aba "Equipamentos" (A:J) · `manutencao-equipamentos.csv`

Cadastro permanente dos equipamentos (nº de série, posição, apelido). Código | Grupo | Equipamento | Localização | Nº do fabricante | Prestador | Situação do cadastro | Observações | Origem e data | Histórico. Quando há vários iguais (elevadores, bombas, portões), cada serviço lançado no Histórico usa esta aba para nomear o equipamento certo; dado permanente nunca fica só na descrição de uma ocorrência.
