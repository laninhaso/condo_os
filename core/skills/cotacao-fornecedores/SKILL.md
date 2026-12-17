---
name: cotacao-fornecedores
description: Pede {{cotacoes.minimo_orcamentos}} orçamentos a fornecedores para um serviço do {{condominio.nome}} (fornecedor novo ou renegociação de contrato), pelo e-mail do condomínio, registra nas planilhas e compara as respostas. Use quando {{gestao.cargo_com_artigo}} pedir cotação ou quando a revisão de contratos indicar renegociação.
---

# Pedido de orçamento a fornecedores — {{condominio.nome}}

Prédio: {{condominio.nome}}, {{condominio.cidade}}/{{condominio.uf}}, {{condominio.tipo}}, {{condominio.blocos}} bloco(s), {{condominio.unidades}} unidades; tem {{caracteristicas}}. Remetente: {{privado.conta.email_condominio}}. Regras completas: `core/regras/cotacoes.md`.

## Regra principal
Sempre {{cotacoes.minimo_orcamentos}} orçamentos de fornecedores diferentes do atual, com o mesmo escopo do contrato vigente.

## Passo a passo
1. **Identificar o serviço** na planilha de Contratos (`{{privado.planilhas.contratos_id}}`) e nos documentos da pasta 03. Conferir se não é uma decisão encerrada: {{#cada decisoes_encerradas}}{{item}} {{/cada}}
2. **Definir o escopo.** Com contrato: o mesmo (pessoal, escala, frequência, materiais, ART, garantias). Sem contrato: escopo padrão de condomínio {{condominio.tipo}}, marcando o que é suposição.
3. **Pesquisar fornecedores** em {{condominio.cidade}} e região. Só contatos do site oficial, com o link da fonte. Não inventar empresas, e-mails ou telefones.
4. **Redigir o e-mail** (cordial e direto, assinatura "{{gestao.assinatura_cargo}}"). Pedir o que está em `core/regras/cotacoes.md`, com prazo de resposta de {{cotacoes.prazo_resposta_dias}} dias. **Nunca revelar {{preferencias.nao_revelar}}.**
5. **Enviar:** fornecedor novo com e-mail de site oficial → pelo e-mail do condomínio (autorizado em {{cotacoes.envio_autorizado_em}}; no máximo {{cotacoes.max_novos_por_semana}} por semana). Só WhatsApp → link `wa.me` (DDD {{whatsapp.ddd_padrao}}) para {{gestao.cargo_com_artigo}} enviar. Fornecedor atual → sempre só esboço.
6. **Registrar** em Contratos (colunas J–P: mercado e cotações, pontos de atenção) e em Pendências (código C# ou M#), para o e-mail semanal acompanhar.
7. **Comparar** quando as respostas chegarem: uma linha por empresa, referência atual, quem não respondeu; com 2+ propostas, recomendação curta terminando com "A decisão é sua." Follow-up depois de {{cotacoes.followup_dias}} dias (mailto em Cco).

## Cuidados
- Dizer quando a decisão precisa do conselho ou de assembleia, conforme a convenção ({{normas.documentos}}).
- Mão de obra terceirizada: Súmula 331 do TST; pedir comprovantes de encargos.
- E-mail devolvido: avisar e buscar outro contato oficial.
