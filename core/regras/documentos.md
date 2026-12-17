# Estrutura do Drive e mapa documentos × controles

## Pastas (raiz "{{memoria.pasta_nome}}")

| Pasta | Conteúdo | Id (privado) |
|---|---|---|
| 01 — Financeiro | balancetes e prestações (nomes padrão) e a planilha Histórico financeiro | `privado.drive.financeiro_id` |
| 02 — Assembleias | subpasta por ano: editais, atas, pautas | `privado.drive.assembleias_id` |
| 03 — Contratos e Fornecedores | contratos; subpasta Propostas e cotações | `privado.drive.contratos_id`, `privado.drive.propostas_id` |
| 04 — Gestão Operacional | instruções aos moradores, manual de faxina, compras | `privado.drive.operacional_id` |
| 05 — Planilhas de Gestão | planilhas de controle | `privado.drive.planilhas_id` |
| 06 — Documentos Institucionais e Normativos | convenção e regimento, também em .md pesquisável | `privado.drive.normativos_id` |
| 07 — Memória do Claude | Registro de documentos processados; Mapa documentos × controles | `privado.drive.memoria_id` |
| 08 — Manutenção e Melhorias | OS, laudos, NFs, garantias | `privado.drive.manutencao_id` |
| 09 — Comunicação | comunicados aos moradores | `privado.drive.comunicacao_id` |
| Template e-mail semanal | componentes do e-mail, cabeçalho, foto | `privado.drive.template_email_id` |

`{{memoria.arquivo}}` e `{{memoria.arquivo_historico}}` ficam na raiz. Não mover.

## Mapa documento → pasta → controle

| Documento | Pasta | Controle a atualizar |
|---|---|---|
| Contrato, aditivo, renovação, rescisão | 03 | Contratos (só colunas do sistema, J–P) |
| Proposta ou cotação de serviço recorrente | 03/Propostas e cotações | Pendências (e Contratos se virar contratação) |
| Proposta de obra ou melhoria | 03/Propostas e cotações | Melhorias (aba Fornecedores) |
| OS, laudo, serviço executado, garantia, NF | 08 | Manutenção (Histórico; garantia na coluna J) |
| Compra de material de limpeza | 04 | (lista e fornecedores não são alterados por automação) |
| Balancete, prestação de contas | 01 | Histórico financeiro |
| Unidades em débito | 01 | sem planilha; alimenta o e-mail semanal |
| Ata, edital, pauta | 02/<ano> | deliberações viram linhas em Pendências ou Melhorias |
| Convenção, regimento, normas | 06 | manter também em Markdown |
| Comunicado aos moradores | 09 | — |

Regras: não criar planilha onde já existe controle; não alterar estrutura nem fórmulas; nunca apagar linhas; divergência entre documentos é sinalizada, não corrigida; a gestão documental não envia nem responde e-mails.
