# E-mail semanal: componentes e compatibilidade — {{condominio.nome_curto}}

> Fonte visual vigente deste condomínio: {{email_semanal.fonte_visual}}. Este arquivo é o padrão do núcleo e vale quando o condomínio não tem template próprio. As regras de compatibilidade (§1) valem sempre.

## 1. Compatibilidade (obrigatório)

- Tudo com CSS inline. O envio pelo conector do Gmail remove `<head>`, `<style>`, classes, o atalho `background:` e imagens de fundo; sobrevivem `background-color` inline e `bgcolor`. Nada de flexbox, grid ou imagens externas.
- Nunca texto branco ou muito claro (se o fundo sumir, o texto some). Cores do layout vêm de bordas e da cor do texto; fundo é só enfeite.
- **Celular:** coluna única fluida; **nenhuma largura fixa em px** em tabela, td, div, imagem ou botão (só `width="100%"` ou nenhuma). Nada lado a lado, exceto a tabela de despesas por grupo (4 colunas curtas). `word-break:break-word; overflow-wrap:anywhere;` em todo bloco de texto.
- Tamanhos mínimos: texto base 17px (line-height 1.55); títulos de seção 22px; título do e-mail 34px; linha da semana 24px; texto secundário 14px; **nada abaixo de 13px**.
- Imagem do cabeçalho: anexo inline `cid:att0`, de índice 0, com o texto dentro da imagem. Cabeçalho salvo no Gmail: "{{email_semanal.cabecalho_email_salvo}}" (não apagar).
- Links diretos (nunca `google.com/url?q=`), nunca `file://`, nunca URL crua visível. `mailto` > ~1.800 caracteres: dois botões.
- Versão texto (`body`) na mesma ordem, com os links escritos e as lacunas no mesmo formato.

## 2. Paleta

| Papel | Cor |
|---|---|
| Primária (títulos, bordas principais, botões dos painéis) | {{email_semanal.paleta.primaria}} |
| Fundo (enfeite opcional) | {{email_semanal.paleta.fundo}} |
| Destaque | {{email_semanal.paleta.destaque}} |
| Texto | #202124 · secundário #5f6368 · lacuna "—" #9aa0a6 |

Cores de status (selos e borda esquerda dos itens): Vencido #d93025 · Vence em breve #e37400 · Aguardando #5f6368 · Agendado #1a73e8 · Em dia/OK #188038 · Em cotação #8e24aa · Sem registro #5f6368 · Novo #8e24aa. Melhorias: Segurança #d93025 · Maior economia #188038 · Cobrança/Caixa #e37400.

## 3. Componentes

- **Título:** bloco de largura total com borda superior grossa na cor primária; "🏢 {{condominio.nome_curto}}" (34px negrito), "Semana de dd/mm a dd/mm" (24px), "Fotografia semanal do condomínio · enviado em dd/mm/aaaa" (14px).
- **Seção:** cartão com borda 1px #dadce0, cantos 8px, padding 16px, 16px entre cartões; título 22px negrito na cor primária, com emoji (⚡ Ações da semana, 📥 Extraordinário, 🔧 Manutenção, 📄 Contratos, 🧹 Material de limpeza, 🔎 Orçamentos e cotações, 💰 Financeiro, 🏗️ Melhorias, 📌 Outros pontos, ⚠️ Pontos de atenção, 🏢 Painéis).
- **Alerta financeiro:** borda 2px #d93025 e borda esquerda 8px #d93025; título #d93025.
- **Ações da semana:** borda esquerda 6px #f9a825. **Extraordinário:** borda esquerda 6px #8e24aa. **Melhorias:** borda esquerda 6px na cor primária. **Pontos de atenção:** borda esquerda 6px #d93025.
- **Link da planilha:** linha própria logo abaixo do título da seção, "Abrir planilha ↗" (15px negrito #1a73e8). Financeiro: "Balancete ↗ · Prestação de contas ↗ · Histórico ↗".
- **Item:** borda esquerda 4px na cor do status + selo contornado (13px negrito, borda 1px, padding 2px 8px, cantos 10px).
- **Mensagem sugerida:** borda esquerda 3px #dadce0, padding-left 10px, itálico, 15px, #3c4043.
- **Botões** (nunca omitir): cada um no seu `<div style="margin:10px 0">`, âncora `display:inline-block; padding:12px 18px; border-radius:6px; border:2px solid <cor>; color:<cor>; font-weight:bold; font-size:16px; text-decoration:none`. WhatsApp: borda #25d366, texto #128c4a. E-mail, Responder, Abrir e-mail, Enviar follow-up, Pedir à administradora: #1a73e8. Cobrar a administradora (alerta): #d93025. Follow-up para todos: borda 3px, cor primária, 17px. Painéis: cor primária.
- **Recomendação:** borda 1px #188038 e borda esquerda 5px #188038, padding 10px, começando com "⭐ Recomendação:".
- **Cartões do financeiro:** empilhados, 100%, 10px entre eles; rótulo 14px cinza maiúsculo, valor 28px negrito, variação 16px negrito (▲/▼, verde #188038 / vermelho #d93025). Lacuna: borda 1px tracejada #9aa0a6, valor "—" cinza, ação 14px itálico.
- **Lacuna:** "—" #9aa0a6 + parêntese 14px itálico #5f6368; ação por e-mail → link "Pedir" (15px negrito #1a73e8).
- Bastante espaço em branco; no máximo 2 linhas por item antes dos botões.
