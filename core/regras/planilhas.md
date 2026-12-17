# Regras das planilhas

- Locale pt_BR: fórmulas com `;`, datas `dd/mm/aaaa`; "Última atualização" em `AAAA-MM-DD` onde o modelo pedir.
- **Nunca apagar linhas.** Status muda, a linha fica.
- Histórico datado em coluna própria: acrescentar `; dd/mm/aaaa: o que mudou (fonte: e-mail, planilha ou relato)`.
- Cada automação escreve só nas colunas dela (indicadas em cada modelo de `core/planilhas/`). Colunas do usuário e de fórmula não se tocam.
- Não alterar cabeçalhos, estrutura nem fórmulas de planilha existente. Linha nova copia as fórmulas da anterior.
- Não criar planilha onde já existe controle.
- Planilha nova é criada **pelo conector** a partir do `.csv` do modelo, para que o conector possa atualizá-la depois.
- Divergência entre fontes: anotar, não corrigir.

## Planilhas do sistema

| Modelo | Arquivo | Id (privado) |
|---|---|---|
| Pendências da semana | `planilhas/pendencias.md` | `privado.planilhas.pendencias_id` |
| Manutenção | `planilhas/manutencao.md` | `privado.planilhas.manutencao_id` |
| Contratos | `planilhas/contratos.md` | `privado.planilhas.contratos_id` |
| Material de limpeza | `planilhas/material-limpeza.md` | `privado.planilhas.limpeza_id` |
| Melhorias e eventos extraordinários | `planilhas/melhorias.md` | `privado.planilhas.melhorias_id` |
| Histórico financeiro | `planilhas/historico-financeiro.md` | `privado.planilhas.historico_financeiro_id` |
| Registro de documentos processados | `planilhas/registro-documentos.md` | `privado.planilhas.registro_documentos_id` |
