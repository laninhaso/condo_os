# Planilha: Registro de documentos processados — {{condominio.nome_curto}}

Id: `{{privado.planilhas.registro_documentos_id}}` · na pasta 07 — Memória do Claude · `registro-documentos.csv`

Serve para não processar o mesmo e-mail ou documento duas vezes. Uma linha por e-mail ou arquivo processado: Processado em | Origem (Gmail / Drive) | Identificador (id da mensagem ou do arquivo) | Remetente | Documento | Mês ou data de referência | Pasta | Controle atualizado | Observações.

Mapa documentos × controles (doc `{{privado.documentos.mapa_documentos_id}}`): versão do núcleo em `core/regras/documentos.md`.

> Colunas propostas pelo núcleo. Se o condomínio já tem um registro com outras colunas, mantenha as dele (não alterar estrutura) e registre a diferença na memória.

## Abas de controle das rotinas (0.10.0)

- **Execuções** (`registro-execucoes.csv`): Rotina | Início | Fim | Resultado (OK / Parcial / Falha) | Corte | Resumo. Uma linha por execução de qualquer rotina, inclusive as que encerram cedo (`core/regras/rotinas.md`).
- **Alertas emitidos** (`registro-alertas-emitidos.csv`): Planilha | Item | Tipo | Data-alvo | Antecedência | Emitido em | Canal | Situação (Ativo / Substituído / Resolvido) | Observação. Alerta só entra depois do e-mail enviado; chave "planilha|linha|tipo|data-alvo|faixa".
- No primeiro condomínio a aba principal tem 14 colunas (A data da execução, B id da mensagem, C data do e-mail, D remetente, E assunto, F documento, G decisão, H destino no Drive, I planilha afetada, J observação, K aba e linha, L status, M natureza, N link). Condomínio novo pode adotar essa forma.
