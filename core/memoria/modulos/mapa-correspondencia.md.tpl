# Mapa de correspondência – {{condominio.nome}}

> Diz ONDE cada informação mora e quem lê cada faixa. Não guarda dados: só endereços. Ids das planilhas: {{memoria.arquivo}}, seção Fontes. Ler quando chegar informação sem destino óbvio, ao criar campo ou aba, ou ao mexer no painel ou na vitrine. Mudou uma fonte: atualize no mesmo dia. Última linha: "FIM DO MAPA".

## A. Informação nova → onde registrar
| O que chegou | Planilha › aba | Colunas / regra | Também atualizar |
| :-- | :-- | :-- | :-- |
| Identificação permanente de equipamento | Manutenção › Equipamentos | A código, B grupo, C equipamento, D localização, E nº do fabricante, F prestador, G situação do cadastro, H obs., I origem e data, J histórico | Controle B |
| Manutenção feita, peça trocada, valor, garantia | Manutenção › Histórico | data de execução, valor, obs., garantia da peça, link | Controle E; nunca C e D |
| Periodicidade, prestador, telefone de manutenção | Manutenção › Controle | F a K | Pendências, se houver item aberto |
| Contrato, aditivo, valor, vigência, reajuste | Contratos | colunas da gestão não são alteradas pelo sistema | Histórico de alterações |
| Pendência, cotação, dúvida, ponto de atenção | Pendências › Pendências | A:K (K = Origem) | — |
| Concluído, Reaberto, Relato, Resposta, Recado | Pendências › Relatos | só acréscimo; fila A:N | a linha do item |
{{#se modulos.melhorias}}| Obra ou investimento com decisão e dinheiro | Melhorias › Melhorias | B#; status Aberto, Em espera, Aprovado, Em execução, Concluído, Descartado | Fornecedores, Rateio |
{{/se}}| Balancete, prestação, saldo do fundo, inadimplência (totais) | Histórico financeiro | uma linha por mês | Drive 01 |
{{#se modulos.limpeza}}| Material de limpeza | Material de limpeza › Lista, Fornecedor, Compras mensais | Registro de alterações | — |
{{/se}}| Identificação do condomínio, órgãos, administradora, advogado, canais, links, decisões duradouras | Pendências › Cadastro do condomínio | A item, B valor, C categoria, D origem e data, E conflitos, F histórico | — |
| Regra permanente | {{memoria.arquivo}} ou o regras-*.md do assunto | — | nunca dado operacional |

Sem categoria evidente: procure a linha existente; dado permanente de equipamento ou instalação vai para Equipamentos; o que pede ação vai para Pendências (processo "Outros" ou "Atenção"); se nada couber, proponha o campo antes de criar.

## B. Quem lê o quê
| Leitor | Lê | Risco ao mudar |
| :-- | :-- | :-- |
| Painel | Pendências A:J; Melhorias A:Q; Manutenção Controle A:K; Histórico financeiro A:Q; Relatos A:N (grava); aba Painel B1 (id da planilha semanal) | inserir, mover ou renomear coluna ou aba nessas faixas quebra o painel; aba nova não |
| Rotina de e-mails | Gmail; Relatos N; Registro B; grava em Pendências, Manutenção, Contratos, Material de limpeza, Histórico financeiro, Execuções | mudança de coluna exige editar o módulo de e-mails |
| Rotina de alertas | Pendências, Relatos, Contratos, Manutenção; Alertas emitidos | idem, módulo de gestão documental |
| Vitrine (semanal) | Pendências, Melhorias, Manutenção Histórico (ano: data, grupo, valor), Histórico financeiro, Relatos | módulo do e-mail semanal |
| Conferência do Drive | pastas, este mapa, Execuções | buscar arquivos por título e pasta |

## C. Painel e vitrine → fonte
- Painel: ações da semana, curadoria, fila, mensagens e perguntas vêm do JSON v4 da semana; o resto o painel lê das planilhas (`core/interfaces/painel-formato-v4.md`).
- Vitrine: números (Pendências e Melhorias, Histórico financeiro, saldo do fundo no banco), feito na semana (Relatos e históricos datados), manutenção do ano (Histórico, sem seguro e sem mensalidades), financeiro com inadimplência em 2 totais anônimos, "Você sabia?" (um fato com fonte), próximos passos (no máximo 3).

FIM DO MAPA
