# Planilha: Material de limpeza — {{condominio.nome_curto}}

Id: `{{privado.planilhas.limpeza_id}}`

- Aba "Lista" · `material-limpeza-lista.csv`: coluna A com quantidade e item, uma linha por item.
- Aba "Fornecedor" · `material-limpeza-fornecedor.csv`: A Nome | B Telefone/WhatsApp | C Preferência | D Pagamento | E E-mail | F Observação.

**Automações não alteram esta planilha.** Ela é lida como está no dia do pedido (`core/prompts/compra-recorrente.md`). Fornecedor com e-mail na coluna E recebe o pedido de cotação direto; os demais, por link `wa.me`.
