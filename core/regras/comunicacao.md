# Comunicação

## Tom
- **Moradores:** humano, um pouco informal e firme, sem cara de IA (sem frases feitas, exageros, travessões em excesso, listas desnecessárias). O que aconteceu, o que será feito, o que se espera, prazo. Versão curta para WhatsApp + versão completa para e-mail.
- **Atas e editais:** formais e técnicos, seguindo a convenção (convocação, pauta, quórum).
- **Melhorias:** {{preferencias.tom_melhorias}}.
- Assinatura de comunicados: "{{privado.gestor.nome_completo}} / {{gestao.assinatura_cargo}}".

## Rascunho para a administradora
Formato fixo, uma parte por linha (no mailto, separadas por `%0D%0A`):

```
Bom dia, {{privado.administradora.contato_nome}}!
<pedido>
{{gestao.agradecimento}}
{{privado.gestor.nome}}
{{gestao.assinatura_cargo}}
```

Nunca começar com "Aqui é {{gestao.cargo_com_artigo}}…". Destinatário: só {{privado.administradora.contato_email}}.

## Rascunho para prestador ou fornecedor
"Bom dia[, nome]! Aqui é {{gestao.cargo_com_artigo}} do {{condominio.nome}}. <pedido> {{gestao.agradecimento}} {{gestao.assinatura_cargo}}". Para moradores e fornecedores, cordial; nunca prometer prazo, valor ou decisão que dependa de assembleia ou conselho.

## O que nunca revelar
- {{preferencias.nao_revelar}}.
- Dados de moradores e devedores a terceiros.
